"""Stands in for Stripe's Checkout: the API calls the app makes, and the payment page the buyer
sees. Paying sends a signed `checkout.session.completed` event to the API's webhook, as Stripe
would. It keeps sessions in memory and never keeps or prints a card number.

Cards, as in Stripe's sandbox: 4242 4242 4242 4242 pays, any other is declined.

Each key belongs to an account, as Stripe's do: the key's name, without an `sk_test_` or
`sk_live_` start or a `.2`-style ending. So `made-up-stripe` and `made-up-stripe.2` are two keys
for one account, and `other-sandbox` is another account. A session is found only with a key for
the account that made it, as in Stripe, where another account's session is `resource_missing`.
A call with no key, as only a test looking in from outside makes, sees every account's."""

import asyncio
import hashlib
import hmac
import json
import re
import secrets
import time
from html import escape
from typing import Any
from urllib.parse import parse_qsl

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.auctions.bidding import dollars
from app.settings import get_settings

router = APIRouter(prefix="/stripe")
sessions: dict[str, dict[str, Any]] = {}
_sending: set[asyncio.Task[None]] = set()

GOOD_CARD = "4242424242424242"


async def _form(request: Request) -> dict[str, str]:
    """A form-encoded body, as Stripe's library and the payment page send. FastAPI's own form
    reading needs a package the app does not."""
    return dict(parse_qsl((await request.body()).decode()))


def _expire_if_due(session: dict[str, Any]) -> dict[str, Any]:
    if session["status"] == "open" and session["expires_at"] <= time.time():
        session["status"] = "expired"
    return session


def _account(request: Request) -> str | None:
    """The account of the key the call was made with, or None for a call with no key."""
    key = request.headers.get("authorization", "").removeprefix("Bearer ")
    if not key:
        return None
    name = re.sub(r"^[sr]k_(test|live)_", "", key).partition(".")[0]
    return f"acct_local_{name}"


def _sees(request: Request, session: dict[str, Any]) -> bool:
    """The caller's key belongs to the account that made the session, or the call has no key."""
    account = _account(request)
    return account is None or session["_account"] == account


def _of(request: Request, session_id: str) -> bool:
    """The session exists, for the caller."""
    return session_id in sessions and _sees(request, sessions[session_id])


@router.get("/v1/account")
async def account(request: Request) -> dict[str, Any]:
    """Answers as https://docs.stripe.com/api/accounts/retrieve does, for the key's account."""
    return {"id": _account(request), "object": "account"}


def _find(session_id: str) -> dict[str, Any]:
    if session_id not in sessions:
        raise HTTPException(404, "There is no such payment page.")
    return _expire_if_due(sessions[session_id])


def _refused(status: int, code: str, message: str) -> JSONResponse:
    """An error as Stripe's API answers one, which its library reads [46]."""
    return JSONResponse(
        {"error": {"type": "invalid_request_error", "code": code, "message": message}},
        status_code=status,
    )


def _missing(session_id: str) -> JSONResponse:
    return _refused(
        404, "resource_missing", f"No such checkout.session: '{session_id}'"
    )


@router.post("/v1/checkout/sessions")
async def create(request: Request) -> dict[str, Any]:
    """Answers as https://docs.stripe.com/api/checkout/sessions/create does, for what the app
    sends. The same idempotency key gives the same session."""
    form = await _form(request)
    key = request.headers.get("idempotency-key")
    for session in sessions.values():
        if key and session["_key"] == key and session["_account"] == _account(request):
            return session
    session_id = f"cs_test_{secrets.token_hex(12)}"
    session = {
        "id": session_id,
        "object": "checkout.session",
        "status": "open",
        "payment_status": "unpaid",
        "mode": form.get("mode"),
        "amount_total": int(str(form.get("line_items[0][price_data][unit_amount]"))),
        "currency": form.get("line_items[0][price_data][currency]"),
        "client_reference_id": form.get("client_reference_id"),
        "metadata": {"order_id": form.get("metadata[order_id]")},
        "success_url": form.get("success_url"),
        "cancel_url": form.get("cancel_url"),
        "expires_at": int(str(form.get("expires_at"))),
        "url": f"{request.base_url}stripe/pay/{session_id}",
        "_key": key,
        "_account": _account(request),
        "_name": form.get("line_items[0][price_data][product_data][name]"),
    }
    sessions[session_id] = session
    return session


@router.get("/v1/checkout/sessions")
async def list_sessions(request: Request) -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            _expire_if_due(session)
            for session in sessions.values()
            if _sees(request, session)
        ],
        "has_more": False,
    }


@router.get("/v1/checkout/sessions/{session_id}", response_model=None)
async def retrieve(session_id: str, request: Request) -> dict[str, Any] | JSONResponse:
    if not _of(request, session_id):
        return _missing(session_id)
    return _find(session_id)


@router.post("/v1/checkout/sessions/{session_id}/expire", response_model=None)
async def expire(session_id: str, request: Request) -> dict[str, Any] | JSONResponse:
    """Only an open session can be expired [47]."""
    if not _of(request, session_id):
        return _missing(session_id)
    session = _find(session_id)
    if session["status"] != "open":
        return _refused(
            400,
            "checkout_session_not_open",
            "Only Checkout Sessions with a status of open can be expired.",
        )
    session["status"] = "expired"
    _send_event("checkout.session.expired", session_id)
    return session


@router.get("/pay/{session_id}", response_class=HTMLResponse)
async def payment_page(session_id: str) -> HTMLResponse:
    return _page(_find(session_id))


@router.post("/pay/{session_id}", response_model=None)
async def pay(session_id: str, request: Request) -> HTMLResponse | RedirectResponse:
    card = (await _form(request)).get("card", "")
    session = _find(session_id)
    if session["status"] != "open":
        return _page(session)
    if "".join(card.split()) != GOOD_CARD:
        return _page(session, "Your card was declined.", 402)
    session["status"] = "complete"
    session["payment_status"] = "paid"
    _send_event("checkout.session.completed", session_id)
    return RedirectResponse(str(session["success_url"]), status_code=303)


def _page(session: dict[str, Any], error: str = "", status: int = 200) -> HTMLResponse:
    price = dollars(int(session["amount_total"]))
    back = escape(str(session["cancel_url"]))
    if session["status"] != "open":
        body = "<p>This payment page has closed.</p>"
    else:
        alert = f'<p role="alert" class="bad">{escape(error)}</p>' if error else ""
        body = f"""<p>{escape(str(session["_name"]))}</p>
<form method="post">
  {alert}
  <label for="card">Card number</label>
  <input id="card" name="card" inputmode="numeric" autocomplete="off">
  <button>Pay {price}</button>
</form>"""
    return HTMLResponse(
        f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Pay {price} · Stripe stand-in</title>
<style>
body {{ font: 16px system-ui, sans-serif; max-width: 26rem; margin: 3rem auto; padding: 0 1rem; }}
label, input, button {{ display: block; width: 100%; margin: 0.5rem 0; font: inherit; }}
input, button {{ padding: 0.75rem; box-sizing: border-box; }}
.bad {{ color: #b3261e; }}
</style></head>
<body><main>
<h1>Test mode payment</h1>
<p>A stand-in for Stripe's page. No real money moves.</p>
{body}
<p><a href="{back}">Back to Lotline</a></p>
</main></body></html>""",
        status_code=status,
    )


def _send_event(kind: str, session_id: str) -> None:
    """Delivers the event after this answer, as Stripe does, signed with the webhook's secret."""
    task = asyncio.create_task(_deliver(kind, session_id))
    _sending.add(task)
    task.add_done_callback(_sending.discard)


async def _deliver(kind: str, session_id: str) -> None:
    settings = get_settings()
    body = json.dumps(
        {
            "id": f"evt_{secrets.token_hex(12)}",
            "object": "event",
            "type": kind,
            "created": int(time.time()),
            "data": {"object": {"id": session_id, "object": "checkout.session"}},
        }
    ).encode()
    stamp = int(time.time())
    secret = settings.stripe_webhook_secret.get_secret_value().encode()
    mac = hmac.new(secret, f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"http://{settings.api_host}/api/stripe/webhook",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "Stripe-Signature": f"t={stamp},v1={mac}",
                },
            )
    except httpx.HTTPError:
        # Stripe too gives up for now, and the buyer's return settles the order.
        pass
