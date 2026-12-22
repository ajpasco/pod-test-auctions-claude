"""Tickets that tell the live connection who is watching."""

from fastapi import APIRouter, Depends

from app.dependencies import CurrentUser, DbSession, csrf_check, current_user
from app.live import tickets
from app.schemas.live_tickets import LiveTicketOut

router = APIRouter(
    prefix="/api/live-tickets",
    tags=["live tickets"],
    dependencies=[Depends(current_user)],
)


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def make_live_ticket(user: CurrentUser, db: DbSession) -> LiveTicketOut:
    made = await tickets.make(db, user.id)
    return LiveTicketOut(ticket=made.ticket, expires_at=made.expires_at)
