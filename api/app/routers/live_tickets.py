"""Tickets that tell the live connection who is watching."""

from fastapi import APIRouter, Depends

from app.dependencies import (
    CurrentUser,
    DbSession,
    SessionToken,
    csrf_check,
    current_user,
)
from app.live import tickets
from app.schemas.live_tickets import LiveTicketOut

router = APIRouter(
    prefix="/api/live-tickets",
    tags=["live tickets"],
    dependencies=[Depends(current_user)],
)


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def make_live_ticket(
    user: CurrentUser, db: DbSession, session_token: SessionToken = None
) -> LiveTicketOut:
    # A ticket for this session: when the session ends, so does the live status it gave.
    made = await tickets.make(db, user.id, session_token or "")
    return LiveTicketOut(ticket=made.ticket, expires_at=made.expires_at)
