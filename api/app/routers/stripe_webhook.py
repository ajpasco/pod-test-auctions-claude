"""The payment events Stripe sends to `API_HOST`."""

from typing import Annotated

from fastapi import APIRouter, Header, Request

from app import tasks
from app.dependencies import DbSession
from app.payments import events

public = APIRouter(prefix="/api/stripe/webhook", tags=["stripe webhook"])

# Seconds to wait for the queue. A job not queued is started by the sweep.
QUEUE_SECONDS = 1


@public.post("", status_code=204)
async def receive_stripe_event(
    request: Request,
    db: DbSession,
    stripe_signature: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> None:
    """Has no Origin or CSRF check, as Stripe is not a browser. It must verify Stripe's signature
    on the raw body before anything else."""
    job = await events.receive(db, await request.body(), stripe_signature)
    if job:
        await tasks.start_or_leave(job, QUEUE_SECONDS, wanted=True, wait=0)
