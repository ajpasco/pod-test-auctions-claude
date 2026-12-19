"""The payment events Stripe sends to `API_HOST`."""

from fastapi import APIRouter, Request

from app.ops.errors import NotAvailable

public = APIRouter(prefix="/api/stripe/webhook", tags=["stripe webhook"])


@public.post("", status_code=204)
async def receive_stripe_event(request: Request) -> None:
    """Has no Origin or CSRF check, as Stripe is not a browser. It must verify Stripe's signature
    on the raw body before anything else."""
    raise NotAvailable
