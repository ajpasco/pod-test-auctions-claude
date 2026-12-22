"""One page's live connection: what it asks for, and what it is sent."""

import asyncio

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from starlette.websockets import WebSocketState

from app.live import state, tickets
from app.live.hub import Hub, Viewer
from app.settings import get_settings

# The close code for a request the API will not serve (RFC 6455, 7.4.1).
REFUSED = 1008
# 100 lot numbers of up to 19 digits, with room to spare.
LONGEST_MESSAGE = 4096


class Refused(Exception):
    """A message the API does not accept."""


def allowed(socket: WebSocket) -> bool:
    """Only the app's own pages may connect (REQ-16 AC1)."""
    return socket.headers.get("origin") == get_settings().app_origin


async def serve(socket: WebSocket, hub: Hub) -> None:
    """Runs an accepted connection until the page leaves or sends what it may not. Nothing about
    the page is kept after it."""
    viewer = Viewer()
    writing = asyncio.create_task(_write(socket, viewer))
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
                    viewer.user_id = await tickets.use(db, asked.ticket)
            first = False
            await _follow(hub, viewer, asked.lots)
    except Refused:
        await socket.close(REFUSED)
    except WebSocketDisconnect:
        pass
    finally:
        hub.leave(viewer)
        writing.cancel()
        await asyncio.gather(writing, return_exceptions=True)


def _asked(text: object) -> state.FollowIn:
    if not isinstance(text, str) or len(text) > LONGEST_MESSAGE:
        raise Refused
    try:
        return state.FollowIn.model_validate_json(text)
    except ValidationError as error:
        raise Refused from error


async def _follow(hub: Hub, viewer: Viewer, lots: list[int]) -> None:
    async with hub.sessions() as db:
        auctions = await state.auctions_of(db, set(lots))
        if auctions is None:
            raise Refused
        # A bidder's own live lots too, so that an outbid reaches them on any page.
        followed = set(auctions)
        if viewer.user_id is not None:
            followed |= await state.own_auctions(db, viewer.user_id)
        # Followed first, so that no change between the read and the following is missed.
        hub.follow(viewer, followed)
        for auction_id, lot in (await state.read(db, followed)).items():
            viewer.first(auction_id, lot.message_for(viewer.user_id))


async def _write(socket: WebSocket, viewer: Viewer) -> None:
    try:
        while socket.application_state == WebSocketState.CONNECTED:
            for message in await viewer.take():
                await socket.send_text(message)
    except WebSocketDisconnect, RuntimeError, OSError:
        # The page has gone. Reading its connection ends too.
        return
