"""The lost email's Verify result opens that lot's verified result, the checks running at once
(STR-86, BUG-162; REQ-7 AC2, REQ-10 AC9; docs/mockup.html#m-lost)."""

import re
from urllib.parse import urlsplit

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tests.auctions.test_bidding import People
from tests.notify.conftest import Postmark
from tests.notify.test_bidding_emails import LOT, lot, people
from tests.notify.test_close_emails import LOST, close_and_send, only, three_bids

__all__ = ["lot", "people"]

pytestmark = pytest.mark.anyio


async def test_verify_result_in_the_lost_email_opens_the_lots_result(
    db: AsyncSession,
    sessions: async_sessionmaker[AsyncSession],
    people: People,
    lot: int,
    postmark: Postmark,
) -> None:
    who = await three_bids(sessions, people, lot)
    await close_and_send(db, sessions, lot)

    for loser in ("ana", "priya"):
        message = only(postmark, who[loser], LOST)
        (text,) = re.findall(r"Verify result: (\S+)", message["TextBody"])
        (html,) = re.findall(r'href="([^"]+)"[^>]*>Verify result<', message["HtmlBody"])
        for address in (text, html):
            found = urlsplit(address.replace("&amp;", "&"))
            # The lot's own address, so it still opens the lot, with the result asked for.
            assert found.path == f"/lots/{LOT}"
            assert found.query == "verify"
            assert found.fragment == ""
