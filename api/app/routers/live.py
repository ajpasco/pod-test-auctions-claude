"""The live connection that tells open pages about new prices and ends. It sits outside /api."""

from fastapi import APIRouter, WebSocket

from app.live import viewers

public = APIRouter()


@public.websocket("/ws")
async def follow_lots(socket: WebSocket) -> None:
    """Pages from another site are refused before the connection opens."""
    if not viewers.allowed(socket):
        await socket.close(viewers.REFUSED)
        return
    await socket.accept()
    await viewers.serve(socket, socket.app.state.live)
