"""Tickets that tell the live connection who is watching."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user
from app.ops.errors import NotAvailable
from app.schemas.live_tickets import LiveTicketOut

router = APIRouter(
    prefix="/api/live-tickets",
    tags=["live tickets"],
    dependencies=[Depends(current_user)],
)


@router.post("", status_code=201, dependencies=[Depends(csrf_check)])
async def make_live_ticket() -> LiveTicketOut:
    raise NotAvailable
