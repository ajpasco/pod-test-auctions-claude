"""Each account gets at most 5 confirmation links and 5 reset links in any 60 minutes, not in each
window that starts with a first request (BUG-28: REQ-1 AC3, AC4)."""

from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import rate_limits
from app.db.models import Notification, RateLimit, User
from tests.accounts.test_email_confirmation import PATH, TOO_MANY, answer, as_browser
from tests.accounts.test_password_reset import ON_ITS_WAY
from tests.accounts.test_password_reset import ask as ask_for_reset
from tests.accounts.test_sign_in import add_person
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

MINUTE = timedelta(minutes=1)
HOUR = timedelta(hours=1)


async def pass_time(db: AsyncSession, passed: timedelta) -> None:
    """Moves every request the limiter has counted into the past."""
    await db.execute(
        update(RateLimit).values(window_started_at=RateLimit.window_started_at - passed)
    )
    await db.commit()


async def sent(db: AsyncSession, kind: str) -> int:
    await db.rollback()
    return (
        await db.scalar(
            select(func.count()).select_from(Notification).filter_by(kind=kind)
        )
        or 0
    )


@pytest.fixture
async def headers(db: AsyncSession) -> dict[str, str]:
    """Una, signed in, has joined and not confirmed their email."""
    una: User = await add_user(db, "Una Firmed")
    una.email_confirmed_at = None
    await db.commit()
    return as_browser((await sign_in(db, una))["Cookie"].partition("=")[2])


async def test_send_again_counts_any_60_minutes_across_a_windows_end(
    client: AsyncClient, db: AsyncSession, headers: dict[str, str]
) -> None:
    # The first link began a window 59 minutes ago, and four more came at its end.
    assert (await client.post(PATH, headers=headers)).status_code == 204
    await pass_time(db, 59 * MINUTE)
    for _ in range(4):
        assert (await client.post(PATH, headers=headers)).status_code == 204
    # Just after that window ends, the first link is over an hour old: one more may go.
    await pass_time(db, 2 * MINUTE)
    assert (await client.post(PATH, headers=headers)).status_code == 204
    assert await sent(db, "confirm_email") == 6
    # The next would be the sixth within 60 minutes.
    assert answer(await client.post(PATH, headers=headers)) == TOO_MANY
    assert await sent(db, "confirm_email") == 6


async def test_send_again_works_60_minutes_after_the_first(
    client: AsyncClient, db: AsyncSession, headers: dict[str, str]
) -> None:
    for _ in range(5):
        assert (await client.post(PATH, headers=headers)).status_code == 204
    await pass_time(db, 59 * MINUTE)
    assert answer(await client.post(PATH, headers=headers)) == TOO_MANY
    await pass_time(db, MINUTE)
    assert (await client.post(PATH, headers=headers)).status_code == 204
    assert await sent(db, "confirm_email") == 6


async def test_six_reset_requests_within_60_minutes_send_five_emails(
    client: AsyncClient, db: AsyncSession
) -> None:
    await add_person(db)
    assert answer(await ask_for_reset(client)) == ON_ITS_WAY
    await pass_time(db, 59 * MINUTE)
    for _ in range(4):
        assert answer(await ask_for_reset(client)) == ON_ITS_WAY
    await pass_time(db, 2 * MINUTE)
    for _ in range(2):
        assert answer(await ask_for_reset(client)) == ON_ITS_WAY
    # The last was the sixth within 60 minutes, so nothing was sent for it.
    assert await sent(db, "password_reset") == 6

    await pass_time(db, HOUR)
    assert answer(await ask_for_reset(client)) == ON_ITS_WAY
    assert await sent(db, "password_reset") == 7


async def test_the_limiter_counts_any_window(db: AsyncSession) -> None:
    assert await rate_limits.count(db, "links:1", 3, HOUR)
    await pass_time(db, 59 * MINUTE)
    assert [await rate_limits.count(db, "links:1", 3, HOUR) for _ in range(3)] == [
        True,
        True,
        False,
    ]
    await pass_time(db, MINUTE)
    assert [await rate_limits.count(db, "links:1", 3, HOUR) for _ in range(2)] == [
        True,
        False,
    ]
