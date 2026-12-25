"""Restart at the close (REQ-17 AC2, REQ-4 AC4, REQ-7).

Two bidders bid, then the app (both API copies, both front ends and the worker) is stopped just
before the auction's end time and started again after it. PostgreSQL and the stand-ins keep
running, as a host's database and Postmark would. Expected: the auction closes once, as soon as the
app is back, and the winner, the seller and the other bidder each get one email.
"""

import asyncio
from datetime import timedelta

from stage import Proof, Stack, expected, proof

# The worker's sweep starts any email still waiting within a minute; this leaves room for it.
MAIL_WAIT = timedelta(seconds=90)


async def restart(proof: Proof, stack: Stack) -> None:
    want = expected("restart")
    seller = await stack.account("Restart Seller")
    first = await stack.account("Restart Bidder One")
    second = await stack.account("Restart Bidder Two")
    # Over 2 minutes away, so the bids do not move the end.
    lot = await stack.lot(seller, "Restart proof lot", ends_in=timedelta(seconds=150))
    for who, cents in ((first, 150_00), (second, 210_00)):
        answer = await stack.bid(who, lot.auction_id, cents)
        proof.check(f"{who.name}'s bid", 201, answer.status_code if answer else None)
    end = (await stack.row(lot.auction_id))["ends_at"]
    proof.check("the end is as published", lot.ends_at, end)
    proof.note(f"Lot {lot.number} ends at {end.isoformat()} by the database clock.")

    await stack.sleep_until(end - timedelta(seconds=5))
    stack.stop_app()
    stopped = await stack.now()
    proof.note(f"The app was stopped by {stopped.isoformat()}.")
    proof.check("the app was down at the end time", True, stopped <= end)
    await stack.sleep_until(end + timedelta(seconds=10))
    row = await stack.row(lot.auction_id)
    proof.check(
        "the status while the app is down, after the end", "live", row["status"]
    )

    starting = await stack.now()
    stack.start_app()
    proof.note(f"The app was started again from {starting.isoformat()}.")
    status = await stack.wait_closed(lot.auction_id, timedelta(seconds=60))
    proof.check("the auction's status after the restart", "sold", status)
    row = await stack.row(lot.auction_id)
    if row["closed_at"] is not None:
        proof.note(f"Closed at {row['closed_at'].isoformat()}.")
        proof.check(
            "it closed once the app was starting again",
            True,
            row["closed_at"] >= starting,
        )

    entries = await stack.entries(lot.auction_id)
    proof.check(
        "closed entries in the log",
        want["closes"],
        sum(e.kind == "closed" for e in entries),
    )
    proof.check("orders for the auction", 1, await stack.orders(lot.auction_id))

    # Wait for the emails, then a while longer, so a repeat would show.
    deadline = await stack.now() + MAIL_WAIT
    while await stack.now() < deadline:
        mail = stack.mail_for(seller, first, second)
        if all(mail.values()):
            break
        await asyncio.sleep(1)
    await asyncio.sleep(15)
    mail = stack.mail_for(seller, first, second)
    for who, messages in mail.items():
        proof.note(f"Emails to {who.name}: {[m['Subject'] for m in messages]}")
    # Each subject names the auction (REQ-7, STR-42).
    won = [m for m in mail[second] if m["Subject"] == f"You won {lot.title}"]
    sold = [
        m for m in mail[seller] if m["Subject"].startswith(f"{lot.title} sold for ")
    ]
    lost = [m for m in mail[first] if m["Subject"] == f"{lot.title} has ended"]
    proof.check("'You won' emails to the winner", want["emails_to_winner"], len(won))
    proof.check("'sold' emails to the seller", want["emails_to_seller"], len(sold))
    proof.check(
        "'didn't win' emails to the other bidder",
        want["emails_to_runner_up"],
        len(lost),
    )

    code, output = stack.verify(await stack.log_file(lot.auction_id))
    proof.note("The separate verifier says:\n" + output)
    proof.check("the separate verifier's exit code", want["verifier_exit"], code)


if __name__ == "__main__":
    proof("restart", restart)
