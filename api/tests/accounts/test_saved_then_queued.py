"""Once an account or a confirmation link is saved, the answer says so, even when its email could
not be queued. The sweep sends that email (BUG-31: REQ-1 AC2, AC3)."""

import re
from http.cookies import SimpleCookie

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app import tasks
from app.db.models import User
from tests.accounts.test_email_confirmation import (
    EMAIL,
    PATH,
    add_link,
    as_browser,
    confirm,
    resend,
)
from tests.accounts.test_password_reset import RefusingQueue, ShutQueue
from tests.accounts.test_sign_up import add_invite, join
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user, sign_in
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio

Sessions = async_sessionmaker[AsyncSession]
QUEUES = [ShutQueue, RefusingQueue]


def tokens(postmark: Postmark) -> list[str]:
    return [
        re.findall(r"/confirm-email\?token=([\w-]+)", message["TextBody"])[0]
        for message in postmark.messages
    ]


@pytest.fixture
async def una(db: AsyncSession) -> User:
    user = await add_user(db, "Una Firmed")
    user.email_confirmed_at = None
    await db.commit()
    return user


@pytest.mark.parametrize("queue", QUEUES)
async def test_a_sign_up_whose_email_is_not_queued_still_makes_the_account(
    queue: type[RefusingQueue | ShutQueue],
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
) -> None:
    await add_invite(db)
    with tasks.app.replace_connector(queue()):
        joined = await join(client)
    assert joined.status_code == 204
    (header,) = joined.headers.get_list("set-cookie")
    marcus = as_browser(SimpleCookie(header)["lotline_session"].value)
    client.cookies.clear()
    session = await client.get("/api/session", headers=marcus)
    assert session.status_code == 200
    assert session.json()["email_confirmed"] is False

    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    assert [message["To"] for message in postmark.messages] == ["marcus@example.com"]
    (token,) = tokens(postmark)
    assert (await confirm(client, token, marcus)).status_code == 204


@pytest.mark.parametrize("queue", QUEUES)
async def test_send_again_whose_email_is_not_queued_gets_the_usual_answer(
    queue: type[RefusingQueue | ShutQueue],
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    una: User,
) -> None:
    headers = as_browser((await sign_in(db, una))["Cookie"].partition("=")[2])
    with tasks.app.replace_connector(queue()):
        response = await client.post(PATH, headers=headers)
    assert (response.status_code, response.content) == (204, b"")
    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    assert [message["To"] for message in postmark.messages] == [EMAIL]
    (token,) = tokens(postmark)
    assert (await confirm(client, token, headers)).status_code == 204


@pytest.mark.parametrize("queue", QUEUES)
async def test_send_again_from_an_old_link_whose_email_is_not_queued(
    queue: type[RefusingQueue | ShutQueue],
    client: AsyncClient,
    db: AsyncSession,
    sessions: Sessions,
    postmark: Postmark,
    una: User,
) -> None:
    await add_link(db, una)
    with tasks.app.replace_connector(queue()):
        response = await resend(client)
    assert (response.status_code, response.content) == (204, b"")
    for _ in range(2):
        await run_tasks(sessions, sweep=True)
    assert [message["To"] for message in postmark.messages] == [EMAIL]
