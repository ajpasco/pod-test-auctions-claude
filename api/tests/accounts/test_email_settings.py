"""A person chooses which optional emails to get (REQ-7 AC4, REQ-16 AC6)."""

import os
from dataclasses import replace

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.accounts import csrf
from app.db.models import Notification, User
from app.jobs import Job
from app.notify import queue
from app.notify.messages import KINDS
from tests.notify.conftest import Postmark
from tests.notify.kinds import TEST_KINDS
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

PATH = "/api/email-settings"
ALL_ON = {
    "outbid": True,
    "ending_soon": True,
    "lost": True,
    "unsold": True,
    "payment_received": True,
    "order_unpaid": True,
}
ALWAYS_SENT = ("won", "sold", "listing_removed", "invite")


async def browser(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers of the app's own page, with this person signed in."""
    headers = await sign_in(db, user)
    token = headers["Cookie"].partition("=")[2]
    return {
        **headers,
        "Origin": f"http://{os.environ['APP_HOST']}",
        "X-CSRF-Token": csrf.token_for(token),
    }


@pytest.fixture
async def priya(db: AsyncSession) -> User:
    return await add_user(db, "Priya Raman")


@pytest.fixture
async def headers(db: AsyncSession, priya: User) -> dict[str, str]:
    return await browser(db, priya)


@pytest.fixture
def kinds(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every kind a person could try to turn off. The text of the real ones comes with their
    features."""
    for name in ALL_ON:
        kind = replace(TEST_KINDS["test_optional"], turn_off=f"Turn off {name} emails")
        monkeypatch.setitem(KINDS, name, kind)
    for name in ALWAYS_SENT:
        monkeypatch.setitem(KINDS, name, TEST_KINDS["test_required"])


async def save(
    client: AsyncClient, headers: dict[str, str], **changed: object
) -> Response:
    return await client.put(PATH, json=ALL_ON | changed, headers=headers)


async def read(client: AsyncClient, headers: dict[str, str]) -> object:
    response = await client.get(PATH, headers=headers)
    assert response.status_code == 200
    return response.json()


async def ask(db: AsyncSession, user_id: int, *kinds: str) -> list[Job]:
    jobs = [await queue.add(db, kind, 7, user_id=user_id) for kind in kinds]
    await db.commit()
    return jobs


async def sent(db: AsyncSession) -> set[str]:
    await db.rollback()
    found = select(Notification.kind).where(Notification.sent_at.is_not(None))
    return set(await db.scalars(found))


async def test_a_new_account_gets_every_email(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    assert await read(client, headers) == ALL_ON


async def test_what_is_turned_off_stays_off_until_turned_on(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    response = await save(client, headers, lost=False, ending_soon=False)
    chosen = ALL_ON | {"lost": False, "ending_soon": False}
    assert (response.status_code, response.json()) == (200, chosen)
    assert await read(client, headers) == chosen

    assert (await save(client, headers, lost=False)).status_code == 200
    assert await read(client, headers) == ALL_ON | {"lost": False}


@pytest.mark.parametrize("off", ALL_ON)
async def test_only_the_kind_that_is_off_is_not_sent(
    off: str,
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
    headers: dict[str, str],
    kinds: None,
) -> None:
    await save(client, headers, **{off: False})
    jobs = await ask(db, priya.id, *ALL_ON)
    for _ in range(2):
        await run_tasks(sessions, *jobs, sweep=True)
    assert await sent(db) == set(ALL_ON) - {off}
    assert len(postmark.messages) == len(ALL_ON) - 1


async def test_a_kind_turned_off_before_it_is_sent_is_not_sent(
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
    headers: dict[str, str],
    kinds: None,
) -> None:
    jobs = await ask(db, priya.id, "outbid")
    await save(client, headers, outbid=False)
    await run_tasks(sessions, *jobs, sweep=True)
    # Turning it on again does not bring back an email that was skipped.
    await save(client, headers)
    await run_tasks(sessions, *jobs, sweep=True)
    assert postmark.messages == []


@pytest.mark.parametrize("value", [False, "off"])
@pytest.mark.parametrize("kind", ALWAYS_SENT)
async def test_an_email_that_is_always_sent_cannot_be_turned_off(
    kind: str,
    value: object,
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    priya: User,
    headers: dict[str, str],
    kinds: None,
) -> None:
    user_id = priya.id
    before = await every_row(db)
    # Nothing else in the request is saved either.
    response = await save(client, headers, outbid=False, **{kind: value})
    assert response.status_code == 422
    assert set(response.json()["fields"]) == {kind}
    assert await every_row(db) == before

    await run_tasks(sessions, *await ask(db, user_id, kind), sweep=True)
    assert await sent(db) == {kind}
    assert len(postmark.messages) == 1


async def test_a_choice_left_out_is_refused(
    client: AsyncClient, db: AsyncSession, headers: dict[str, str]
) -> None:
    before = await every_row(db)
    response = await client.put(PATH, json={"outbid": False}, headers=headers)
    assert response.status_code == 422
    assert set(response.json()["fields"]) == set(ALL_ON) - {"outbid"}
    assert await every_row(db) == before


async def test_nobody_reads_or_changes_another_persons_settings(
    client: AsyncClient, db: AsyncSession, priya: User, headers: dict[str, str]
) -> None:
    priya_id = priya.id
    await save(client, headers, lost=False)
    theo = await browser(db, await add_user(db, "Theo Lind"))
    before = await every_row(db)

    # There is no way to name another account.
    at_priya = {"user_id": priya_id}
    read_hers = await client.get(PATH, params=at_priya, headers=theo)
    assert read_hers.json() == ALL_ON
    assert (await client.get(f"{PATH}/{priya_id}", headers=theo)).status_code == 404
    assert (await save(client, theo, outbid=False, **at_priya)).status_code == 422
    theirs = await client.put(f"{PATH}/{priya_id}", json=ALL_ON, headers=theo)
    assert theirs.status_code == 404

    # A visitor, another site, and a page of another person's session.
    visitor = {"Origin": headers["Origin"]}
    assert (await client.get(PATH)).status_code == 401
    assert (await save(client, visitor, outbid=False)).status_code == 401
    for changed in (
        {"Origin": "https://evil.example"},
        {"X-CSRF-Token": theo["X-CSRF-Token"]},
    ):
        assert (await save(client, headers | changed, lost=True)).status_code == 403
    assert await every_row(db) == before

    # Theo's own choices leave Priya's as they were.
    assert (await save(client, theo, outbid=False)).status_code == 200
    assert await read(client, headers) == ALL_ON | {"lost": False}
    assert await read(client, theo) == ALL_ON | {"outbid": False}


def test_every_email_with_a_link_to_settings_can_be_turned_off_there() -> None:
    """The email's link says "Turn off ...", so the page must offer it, and no other kind."""
    for name, kind in KINDS.items():
        assert (kind.turn_off is not None) == (name in ALL_ON), name
