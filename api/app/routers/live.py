"""The live connection that tells open pages about new prices and ends. It sits outside /api."""

from fastapi import APIRouter, WebSocket

public = APIRouter()


@public.websocket("/ws")
async def follow_lots(socket: WebSocket) -> None:
    """Refuses every connection until STR-29 builds it."""
    await socket.close()
