"""What both payment proofs share (REQ-17 AC4, REQ-8): an order paid on the stand-in's page, one
payment event signed as Stripe signs it, and the checks that it was recorded once.

The stand-in for Stripe delivers its own event to `API_HOST`, which inside the setup is this
computer's address and so reaches nothing. The order therefore waits for the proof's event, which
is checked before it is sent.
"""

import asyncio
import hashlib
import hmac
import json
import os
import secrets
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import text
from stage import Account, Proof, Stack

HERE = Path(__file__).parent
GOOD_CARD = "4242 4242 4242 4242"


def expected(name: str) -> dict[str, Any]:
    """The proof's expected results, from proof/payments/expected.json."""
    found: dict[str, Any] = json.loads((HERE / "expected.json").read_text("utf-8"))[
        name
    ]
    return found


@dataclass
class Paid:
    order_id: int
    session_id: str
    buyer: Account
    seller: Account


async def order_row(stack: Stack, order_id: int) -> dict[str, Any]:
    async with stack.sessions() as db:
        found = (
            await db.execute(
                text(
                    "SELECT status, final_price_cents, fee_cents, seller_amount_cents,"
                    " stripe_session_id, paid_at FROM orders WHERE id = :id"
                ),
                {"id": order_id},
            )
        ).one()
    return dict(found._mapping)


async def events_for(stack: Stack, session_id: str) -> list[dict[str, Any]]:
    async with stack.sessions() as db:
        found = await db.execute(
            text(
                "SELECT stripe_event_id, type, processed_at FROM payment_events"
                " WHERE stripe_session_id = :id ORDER BY created_at"
            ),
            {"id": session_id},
        )
    return [dict(row._mapping) for row in found]


async def paid_on_the_page(
    proof: Proof, stack: Stack, name: str, price_cents: int
) -> Paid:
    """A sold auction at `price_cents`, its order, and the buyer's card taken on the stand-in's
    page, so the order waits only for the event."""
    seller = await stack.account(f"{name} Seller")
    buyer = await stack.account(f"{name} Buyer")
    lot = await stack.lot(
        seller,
        f"{name} payment proof lot",
        # Over 2 minutes, so the bid sent now does not extend the end (REQ-4).
        ends_in=timedelta(seconds=125),
        starting_price_cents=price_cents,
    )
    # The only bid, at the starting price, so the final price is exactly that.
    answer = await stack.bid(buyer, lot.auction_id, price_cents)
    proof.check("the buyer's bid", 201, answer.status_code if answer else None)
    status = await stack.wait_closed(lot.auction_id, timedelta(minutes=4))
    proof.check("the auction closed sold", "sold", status)

    order_id = None
    for _ in range(120):
        async with stack.sessions() as db:
            order_id = await db.scalar(
                text("SELECT id FROM orders WHERE auction_id = :id"),
                {"id": lot.auction_id},
            )
        if order_id:
            break
        await asyncio.sleep(0.25)
    if order_id is None:
        raise RuntimeError("The sold auction has no order.")

    answer = await stack.http.post(
        f"{stack.api}/api/orders/{order_id}/payment", headers=buyer.headers
    )
    proof.check("Pay gives the payment page", 200, answer.status_code)
    session_id = (await order_row(stack, order_id))["stripe_session_id"]
    page = await stack.http.post(
        f"{stack.local}/stripe/pay/{session_id}",
        data={"card": GOOD_CARD},
        follow_redirects=False,
    )
    proof.check("the stand-in's page takes the card", 303, page.status_code)
    session = (
        await stack.http.get(f"{stack.local}/stripe/v1/checkout/sessions/{session_id}")
    ).json()
    proof.check(
        "the payment page charged the final price",
        price_cents,
        session.get("amount_total"),
    )
    # Long enough for the stand-in's own delivery to have failed or arrived.
    await asyncio.sleep(2)
    proof.check(
        "the order still waits for the payment event",
        ("awaiting_payment", 0),
        (
            (await order_row(stack, order_id))["status"],
            len(await events_for(stack, session_id)),
        ),
    )
    return Paid(order_id, session_id, buyer, seller)


def signed_event(session_id: str) -> tuple[bytes, str]:
    """One `checkout.session.completed` event, and its `Stripe-Signature` header, made with the
    webhook secret as Stripe makes them. Every copy sends the same bytes."""
    body = json.dumps(
        {
            "id": f"evt_proof_{secrets.token_hex(12)}",
            "object": "event",
            "type": "checkout.session.completed",
            "created": int(time.time()),
            "data": {"object": {"id": session_id, "object": "checkout.session"}},
        }
    ).encode()
    stamp = int(time.time())
    secret = os.environ["STRIPE_WEBHOOK_SECRET"].encode()
    mac = hmac.new(secret, f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    return body, f"t={stamp},v1={mac}"


async def send(stack: Stack, address: str, body: bytes, signature: str) -> int | None:
    try:
        answer = await stack.http.post(
            f"{address}/api/stripe/webhook",
            content=body,
            headers={"Content-Type": "application/json", "Stripe-Signature": signature},
        )
    except httpx.HTTPError:
        return None
    return answer.status_code


async def recorded_once(
    proof: Proof,
    stack: Stack,
    paid: Paid,
    want: dict[str, Any],
    deliver: Callable[[bytes, str], Awaitable[list[int | None]]],
) -> None:
    """Sends the event as `deliver` does, then checks it was recorded once, to the cent."""
    body, signature = signed_event(paid.session_id)
    event_id = json.loads(body)["id"]
    answers = await deliver(body, signature)
    proof.check(
        f"the webhook's answers to {want['copies']} copies", want["answers"], answers
    )

    row = await order_row(stack, paid.order_id)
    for _ in range(120):
        if row["status"] != "awaiting_payment":
            break
        await asyncio.sleep(0.25)
        row = await order_row(stack, paid.order_id)
    paid_at = row["paid_at"]
    # Time for any second settling or email to happen, if one were coming.
    await asyncio.sleep(8)
    row = await order_row(stack, paid.order_id)
    proof.check("the order's status", want["order_status"], row["status"])
    proof.check("the order was marked paid once", paid_at, row["paid_at"])

    events = await events_for(stack, paid.session_id)
    proof.check(
        "payment events stored for the session",
        want["events_stored"],
        len(events),
    )
    proof.check(
        "the stored event is the one sent",
        [event_id],
        [event["stripe_event_id"] for event in events],
    )
    proof.check(
        "the stored event is answered",
        True,
        all(event["processed_at"] is not None for event in events),
    )

    proof.check("the final price", want["price_cents"], row["final_price_cents"])
    proof.check("the fee, 5% to the cent", want["fee_cents"], row["fee_cents"])
    proof.check(
        "the seller's amount",
        want["seller_amount_cents"],
        row["seller_amount_cents"],
    )
    proof.check(
        "the fee and the seller's amount add up to the price",
        row["final_price_cents"],
        row["fee_cents"] + row["seller_amount_cents"],
    )
    seen = await stack.http.get(
        f"{stack.api}/api/orders/{paid.order_id}", headers=paid.seller.headers
    )
    shown = seen.json()
    proof.check(
        "the seller's order page: price, fee and amount owed",
        [want["price_cents"], want["fee_cents"], want["seller_amount_cents"]],
        [
            shown.get("final_price_cents"),
            shown.get("fee_cents"),
            shown.get("seller_amount_cents"),
        ],
    )

    # The sweep sends payment emails within a minute (D-5); then time for any second one.
    to_buyer: list[dict[str, Any]] = []
    to_seller: list[dict[str, Any]] = []
    for _ in range(90):
        mail = stack.mail_for(paid.buyer, paid.seller)
        to_buyer = [
            m for m in mail[paid.buyer] if "Payment received" in str(m.get("Subject"))
        ]
        to_seller = [
            m for m in mail[paid.seller] if " paid for " in str(m.get("Subject"))
        ]
        if to_buyer and to_seller:
            break
        await asyncio.sleep(1)
    await asyncio.sleep(10)
    mail = stack.mail_for(paid.buyer, paid.seller)
    to_buyer = [
        m for m in mail[paid.buyer] if "Payment received" in str(m.get("Subject"))
    ]
    to_seller = [m for m in mail[paid.seller] if " paid for " in str(m.get("Subject"))]
    proof.check("payment emails to the buyer", want["emails_to_buyer"], len(to_buyer))
    proof.check(
        "payment emails to the seller", want["emails_to_seller"], len(to_seller)
    )
    proof.check(
        "the seller's email gives the fee and the amount owed",
        True,
        any(
            want["seller_email_says"] in json.dumps(m, ensure_ascii=False)
            for m in to_seller
        ),
    )
