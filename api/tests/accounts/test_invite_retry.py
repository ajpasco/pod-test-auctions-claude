"""An admin sends an invite again, as after a lost answer, and it still admits one account
(BUG-31: REQ-1 AC1, REQ-11 AC1)."""

import re

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.db.models import User
from tests.accounts.test_password_reset import RefusingQueue, ShutQueue
from tests.accounts.test_sign_up import EXPIRED, GOOD, join
from tests.admin.test_invites import add_admin, browser, send
from tests.notify.conftest import Postmark
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]

RETRY = "retry@example.com"


@pytest.fixture
async def admin(db: AsyncSession) -> dict[str, str]:
    return await browser(db, await add_admin(db))


def tokens(postmark: Postmark, to: str) -> list[str]:
    """The token in each invite sent to this address, the oldest first."""
    return [
        re.findall(r"/join\?token=([\w-]+)", message["TextBody"])[0]
        for message in postmark.messages
        if message["To"] == to
    ]


def outcome(response: Response) -> tuple[int, object]:
    return response.status_code, response.json() if response.content else None


async def accounts(db: AsyncSession) -> int:
    await db.rollback()
    return await db.scalar(select(func.count()).select_from(User)) or 0


async def test_an_invite_sent_again_admits_one_account(
    client: AsyncClient,
    db: AsyncSession,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    # The first answer is lost after its email has gone out, so the admin sends it again.
    assert (await send(client, admin, RETRY)).status_code == 201
    await run_tasks(sessions, sweep=True)
    again = await send(client, admin, RETRY)
    assert again.status_code == 201
    assert again.json()["email"] == RETRY
    await run_tasks(sessions, sweep=True)

    first, second = tokens(postmark, RETRY)
    before = await accounts(db)
    assert outcome(await join(client, first)) == EXPIRED
    assert (await join(client, second)).status_code == 204
    assert await accounts(db) == before + 1
    other = {"display_name": "Marcus Two", "email": "marcus.two@example.com"}
    for token in (first, second):
        assert outcome(await join(client, token, **other)) == EXPIRED
    assert await accounts(db) == before + 1


async def test_a_second_invite_sent_before_the_first_email_leaves_one_email(
    client: AsyncClient,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    for _ in range(2):
        assert (await send(client, admin, RETRY)).status_code == 201
    await run_tasks(sessions, sweep=True)
    (token,) = tokens(postmark, RETRY)
    assert (await join(client, token)).status_code == 204


async def test_an_address_matches_in_any_letter_case(
    client: AsyncClient,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    assert (await send(client, admin, RETRY)).status_code == 201
    await run_tasks(sessions, sweep=True)
    assert (await send(client, admin, RETRY.upper())).status_code == 201
    await run_tasks(sessions, sweep=True)
    (first,) = tokens(postmark, RETRY)
    (second,) = tokens(postmark, RETRY.upper())
    assert outcome(await join(client, first)) == EXPIRED
    assert (await join(client, second)).status_code == 204


async def test_invites_to_two_addresses_each_work_once(
    client: AsyncClient,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    others = ["one@example.com", "two@example.com"]
    for email in others:
        assert (await send(client, admin, email)).status_code == 201
    await run_tasks(sessions, sweep=True)
    (one,) = tokens(postmark, others[0])
    (two,) = tokens(postmark, others[1])
    assert (await join(client, one)).status_code == 204
    second = {"display_name": "Second Person", "email": "second@example.com"}
    assert (await join(client, two, **second)).status_code == 204
    third = {"display_name": "Third Person", "email": "third@example.com"}
    for token in (one, two):
        assert outcome(await join(client, token, **third)) == EXPIRED


@pytest.mark.parametrize("queue", [ShutQueue, RefusingQueue])
async def test_a_queue_that_fails_after_the_invite_is_saved_leaves_it_to_the_sweep(
    queue: type[RefusingQueue | ShutQueue],
    client: AsyncClient,
    admin: dict[str, str],
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    with tasks.app.replace_connector(queue()):
        response = await send(client, admin, RETRY)
    assert response.status_code == 201
    assert response.json()["email"] == RETRY
    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    (token,) = tokens(postmark, RETRY)
    assert (await join(client, token, **GOOD)).status_code == 204
