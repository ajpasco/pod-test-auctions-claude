"""The layout every email shares."""

import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.notify import queue
from app.notify.email import Email
from tests.notify.conftest import Postmark
from tests.support.accounts import add_user
from tests.support.tasks import run_tasks

pytestmark = pytest.mark.anyio


async def test_an_email_has_the_shared_parts_in_order(
    db: AsyncSession, sessions: async_sessionmaker[AsyncSession], postmark: Postmark
) -> None:
    user = await add_user(db, "Priya Raman")
    for kind in ("test_optional", "test_required"):
        job = await queue.add(db, kind, 7, user_id=user.id)
        await db.commit()
        await run_tasks(sessions, job)
    optional, required = postmark.messages
    origin = f"http://{os.environ['APP_HOST']}"

    for part in ("HtmlBody", "TextBody"):
        body = optional[part]
        places = [
            body.index(text)
            for text in (
                *("A test heading", "The first paragraph.", "Reason: fish"),
                *("/lots/1268", "Turn off test emails"),
            )
        ]
        assert places == sorted(places)
        assert f"{origin}/lots/1268" in body
        assert f"{origin}/settings" in body
        # A kind that is always sent does not offer to stop it.
        assert "/settings" not in required[part]

    # What a person typed is text, never markup.
    assert "fish &amp; &lt;b&gt;chips&lt;/b&gt;" in optional["HtmlBody"]
    assert "fish & <b>chips</b>" in optional["TextBody"]


def test_the_address_of_a_link_is_not_in_the_emails_repr() -> None:
    assert "secret" not in repr(Email("S", "H", (), "View", "/?token=secret"))
