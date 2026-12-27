"""This copy of the API's viewers, and the lots each follows (REQ-5, REQ-16 AC5).

Each copy holds its own. A lot's change is sent as its whole state 200 ms later, and at most once
every 200 ms for each lot: changes in between are folded into the next message. A viewer whose connection is slow
gets only each lot's latest state.
"""

import asyncio
import contextlib
import logging
from collections.abc import Collection

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.live import state
from app.schemas.live import NoticesOut

GAP = 0.2
# Tells a signed-in page that a notice of its person's was written (REQ-23 AC9).
NOTICES = NoticesOut().model_dump_json()
log = logging.getLogger(__name__)


class Viewer:
    """One open page. It keeps only the messages not yet sent, one for each lot. `user_id` is
    the person's who showed a ticket, and None for everyone else."""

    def __init__(self) -> None:
        self.user_id: int | None = None
        self._waiting: dict[int, str] = {}
        self._notices = False
        self._ready = asyncio.Event()
        # Lots that have had a change since the page last asked, so their first state is older.
        self._changed: set[int] = set()
        self._recheck = asyncio.Event()

    async def wait_for_recheck(self, seconds: float) -> None:
        """Until `seconds` pass, or the person's session may have ended."""
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._recheck.wait(), seconds)
        self._recheck.clear()

    def recheck_now(self) -> None:
        self._recheck.set()

    def started(self) -> None:
        self._changed.clear()

    def first(self, auction_id: int, message: str) -> None:
        """A lot's state as the page starts following it, unless a change has already come."""
        if auction_id not in self._changed:
            self._put(auction_id, message)

    def changed(self, auction_id: int, message: str) -> None:
        self._changed.add(auction_id)
        self._put(auction_id, message)

    def notices(self) -> None:
        """One sign however many notices come before it is sent."""
        self._notices = True
        self._ready.set()

    def _put(self, auction_id: int, message: str) -> None:
        self._waiting[auction_id] = message
        self._ready.set()

    async def take(self) -> list[str]:
        """Waits for messages, then hands over all that are waiting."""
        await self._ready.wait()
        self._ready.clear()
        messages = list(self._waiting.values())
        self._waiting.clear()
        if self._notices:
            self._notices = False
            messages.append(NOTICES)
        return messages


class Hub:
    def __init__(self, sessions: async_sessionmaker[AsyncSession]) -> None:
        self.sessions = sessions
        self._watchers: dict[int, set[Viewer]] = {}
        self._following: dict[Viewer, set[int]] = {}
        # A lot's sender waits one gap before each message, which is what spaces them.
        self._senders: dict[int, asyncio.Task[None]] = {}
        self._dirty: set[int] = set()

    def follow(self, viewer: Viewer, auction_ids: Collection[int]) -> None:
        """Replaces the lots the viewer follows."""
        self.leave(viewer)
        self._following[viewer] = set(auction_ids)
        for auction_id in auction_ids:
            self._watchers.setdefault(auction_id, set()).add(viewer)
        viewer.started()

    def leave(self, viewer: Viewer) -> None:
        for auction_id in self._following.pop(viewer, ()):
            watchers = self._watchers[auction_id]
            watchers.discard(viewer)
            if not watchers:
                del self._watchers[auction_id]

    def changed(self, auction_id: int) -> None:
        """Called for each committed change. The lot's sender takes it in its next message."""
        if auction_id not in self._watchers:
            return
        if auction_id in self._senders:
            self._dirty.add(auction_id)
            return
        self._senders[auction_id] = asyncio.create_task(self._send(auction_id))

    def changed_all(self) -> None:
        """After notices may have been missed: every watched lot is sent again."""
        for auction_id in list(self._watchers):
            self.changed(auction_id)

    def signed_out(self, user_id: int) -> None:
        """A session of this person's has ended: their pages read theirs again now."""
        for viewer in list(self._following):
            if viewer.user_id == user_id:
                viewer.recheck_now()

    def signed_out_any(self) -> None:
        """After notices may have been missed: every signed-in page reads its session again."""
        for viewer in list(self._following):
            if viewer.user_id is not None:
                viewer.recheck_now()

    def notices(self, user_id: int) -> None:
        """A notice of this person's was written: their pages load the list again now."""
        for viewer in list(self._following):
            if viewer.user_id == user_id:
                viewer.notices()

    def notices_any(self) -> None:
        """After notices may have been missed: every signed-in page loads its list again."""
        for viewer in list(self._following):
            if viewer.user_id is not None:
                viewer.notices()

    def holds_nothing(self) -> bool:
        return not (self._watchers or self._following or self._senders or self._dirty)

    async def stop(self) -> None:
        senders = list(self._senders.values())
        for sender in senders:
            sender.cancel()
        await asyncio.gather(*senders, return_exceptions=True)

    async def _send(self, auction_id: int) -> None:
        """Waits out the gap, then sends the state as it is by then. A change during the read
        starts another gap."""
        try:
            while True:
                await asyncio.sleep(GAP)
                self._dirty.discard(auction_id)
                if auction_id not in self._watchers:
                    break
                try:
                    async with self.sessions() as db:
                        lot = (await state.read(db, [auction_id])).get(auction_id)
                except SQLAlchemyError:
                    log.exception("a lot's live state could not be read")
                    lot = None
                if lot is not None:
                    for viewer in self._watchers.get(auction_id, ()):
                        viewer.changed(auction_id, lot.message_for(viewer.user_id))
                if auction_id not in self._dirty:
                    break
        finally:
            self._dirty.discard(auction_id)
            del self._senders[auction_id]
