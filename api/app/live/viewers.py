"""One page's live connection: what it asks for, and what it is sent."""

import asyncio
import logging

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.websockets import WebSocketState

from app.live import state, tickets
from app.live.hub import Hub, Viewer
from app.settings import get_settings

# The close code for a request the API will not serve (RFC 6455, 7.4.1).
REFUSED = 1008
# 100 lot numbers of up to 19 digits, with room to spare.
LONGEST_MESSAGE = 4096
# How often, in seconds, a signed-in page's session and own lots are read again, so that a lot bid
# on elsewhere joins (REQ-5 AC5). An ended session is read again at once, on its notice; this is
# the backstop should a notice be missed (REQ-1 AC7).
RECHECK = 2.0
log = logging.getLogger(__name__)


class Refused(Exception):
    """A message the API does not accept."""


def allowed(socket: WebSocket) -> bool:
    """Only the app's own pages may connect (REQ-16 AC1)."""
    return socket.headers.get("origin") == get_settings().app_origin


async def serve(socket: WebSocket, hub: Hub) -> None:
    """Runs an accepted connection until the page leaves or sends what it may not. Nothing about
    the page is kept after it."""
    viewer = Viewer()
    # Known to the hub before its ticket is used, so that a session's end wakes it at once.
    hub.follow(viewer, ())
    page = _Page(hub, viewer)
    writing = asyncio.create_task(_write(socket, viewer))
    rechecking: asyncio.Task[None] | None = None
    first = True
    try:
        while True:
            message = await socket.receive()
            if message["type"] == "websocket.disconnect":
                return
            asked = _asked(message.get("text"))
            # A ticket counts only in the first message, so a page cannot become someone else.
            if first and asked.ticket is not None:
                async with hub.sessions() as db:
                    page.watcher = await tickets.use(db, asked.ticket)
                if page.watcher is not None:
                    viewer.user_id = page.watcher.user_id
                    rechecking = asyncio.create_task(_recheck(page))
            first = False
            await page.follow(asked.lots)
    except Refused:
        await socket.close(REFUSED)
    except WebSocketDisconnect:
        pass
    finally:
        hub.leave(viewer)
        tasks = [task for task in (writing, rechecking) if task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _asked(text: object) -> state.FollowIn:
    if not isinstance(text, str) or len(text) > LONGEST_MESSAGE:
        raise Refused
    try:
        return state.FollowIn.model_validate_json(text)
    except ValidationError as error:
        raise Refused from error


class _Page:
    """The lots one page shows, and, while its session lasts, the live lots its person bid on, so
    that an outbid reaches them on any page."""

    def __init__(self, hub: Hub, viewer: Viewer) -> None:
        self.hub = hub
        self.viewer = viewer
        self.watcher: tickets.Watcher | None = None
        self.shown: set[int] = set()
        self.own: set[int] = set()
        # The page's messages and the rechecks take turns.
        self._turn = asyncio.Lock()

    async def follow(self, lots: list[int]) -> None:
        """The lots the page asks for, each sent as it is now."""
        async with self._turn, self.hub.sessions() as db:
            auctions = await state.auctions_of(db, set(lots))
            if auctions is None:
                raise Refused
            before, ended = await self._read_own(db)
            self.shown = set(auctions)
            after = self.shown | self.own
            await self._start(db, after, after | before if ended else after)

    async def recheck(self) -> None:
        """Reads again whether the session lasts and which lots the person bid on, as they may
        have bid in another tab or on another device."""
        async with self._turn, self.hub.sessions() as db:
            before, ended = await self._read_own(db)
            after = self.shown | self.own
            if ended:
                # Every lot again, now without the standing, so the page stops showing it.
                await self._start(db, after, after | before)
            elif after != before:
                await self._start(db, after, after - before)

    async def _read_own(self, db: AsyncSession) -> tuple[set[int], bool]:
        """The lots followed until now, and whether the session has just ended."""
        before = self.shown | self.own
        ended = self.watcher is not None and not await tickets.lasts(db, self.watcher)
        if ended:
            self.watcher = None
            self.viewer.user_id = None
        self.own = (
            await state.own_auctions(db, self.watcher.user_id)
            if self.watcher is not None
            else set()
        )
        return before, ended

    def drop_standing(self) -> None:
        """Once nothing rechecks the session, the page gets the public messages only."""
        if self.viewer.user_id is None:
            return
        self.watcher = None
        self.viewer.user_id = None
        self.own = set()
        task = asyncio.current_task()
        if task is not None and task.cancelling():
            # The page is leaving, and the hub has let it go.
            return
        # Its lots again, now without the standing, so the page stops showing it.
        self.hub.follow(self.viewer, self.shown)
        for auction_id in self.shown:
            self.hub.changed(auction_id)

    async def _start(
        self, db: AsyncSession, followed: set[int], send: set[int]
    ) -> None:
        # Followed first, so that no change between the read and the following is missed.
        self.hub.follow(self.viewer, followed)
        for auction_id, lot in (await state.read(db, send)).items():
            self.viewer.first(auction_id, lot.message_for(self.viewer.user_id))


async def _recheck(page: _Page) -> None:
    """Until the page's session ends. The standing ends with this, however it ends."""
    try:
        while page.watcher is not None:
            await page.viewer.wait_for_recheck(RECHECK)
            try:
                await page.recheck()
            except SQLAlchemyError:
                log.exception("a live page's session could not be read again")
    finally:
        page.drop_standing()


async def _write(socket: WebSocket, viewer: Viewer) -> None:
    try:
        while socket.application_state == WebSocketState.CONNECTED:
            for message in await viewer.take():
                await socket.send_text(message)
    except WebSocketDisconnect, RuntimeError, OSError:
        # The page has gone. Reading its connection ends too.
        return
