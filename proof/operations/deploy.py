"""Deploy without downtime (REQ-16 AC8, REQ-5, REQ-7).

Bidders raise their maximums on one lot every few seconds, visitors load its page and the home
page, and a person keeps the lot page open in Chromium, through the load balancer, while the next
release replaces the running one by docs/deploy.md's "Later deploys". Another auction ends during
the deploy: its end falls between the new copies taking traffic and the worker's restart.

Expected: no failed page or bid; the open page reconnects, and shows a bid made after the deploy
with no reload; the deployed commit is the next release's; and the auction that ended during the
deploy is closed once, with one set of emails, and its result verifies.
"""

import asyncio
import json
import os
import subprocess
import tempfile
from datetime import timedelta
from pathlib import Path

from _ops import HERE, Clock, Traffic, deploy, expected, price_text, script
from stage import Proof, Stack, proof

# The worker's sweep starts any email still waiting within a minute; this leaves room for it.
MAIL_WAIT = timedelta(seconds=90)


async def deploy_(proof: Proof, stack: Stack) -> None:
    want = expected("deploy")
    clock = Clock()
    seller = await stack.account("Deploy Seller")
    bidders = [await stack.account(f"Deploy Bidder {n}") for n in range(1, 7)]
    lot = await stack.lot(seller, "Deploy proof lot", timedelta(hours=2))
    first, second = bidders[:2]
    # It ends during the deploy. Its bids come over 2 minutes before, so they do not move the end.
    ending = await stack.lot(
        seller, "Deploy ending lot", timedelta(seconds=want["ending_in_seconds"])
    )
    for who, cents in ((first, 150_00), (second, 210_00)):
        answer = await stack.bid(who, ending.auction_id, cents)
        proof.check(
            f"{who.name}'s bid on {ending.title}",
            201,
            answer.status_code if answer else None,
        )
    end = (await stack.row(ending.auction_id))["ends_at"]
    proof.note(f"{ending.title} ends at {end.isoformat()} by the database clock.")

    signal = Path(tempfile.mkdtemp()) / "price"
    # It runs beside the proof, which reads its answer in a thread.
    watcher = subprocess.Popen(  # noqa: ASYNC220
        [
            "node",
            str(HERE / "live-page.mjs"),
            stack.web,
            str(lot.number),
            lot.title,
            str(signal),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    traffic = Traffic(stack, clock, lot, bidders)
    traffic.start()
    try:
        await asyncio.sleep(want["warm_up_seconds"])
        proof.note(f"{clock():.1f}s: before the deploy, {traffic.summary()}")

        async def until_the_end() -> None:
            # Step 4 starts a second before the end. Moving the traffic alone takes longer, so the
            # end comes as the old copies stop and the worker restarts.
            await stack.sleep_until(end - timedelta(seconds=1))
            proof.note(f"{clock():.1f}s: {ending.title} ends in 1 second.")

        started = await stack.now()
        await deploy(proof, clock, before_step_4=until_the_end)
        finished = await stack.now()
        proof.check(
            f"{ending.title} ends during the deploy", True, started < end < finished
        )
        code, said = await asyncio.to_thread(script, "bin/deployed-commit")
        proof.check(
            "bin/deployed-commit gives the next release",
            [0, os.environ["PROOF_NEXT_COMMIT"]],
            [code, said],
        )
        await asyncio.sleep(want["after_seconds"])
    finally:
        await traffic.stop()
    proof.note(f"{clock():.1f}s: the traffic stopped. {traffic.summary()}")
    proof.check("failed bids", [], traffic.failures("bid"))
    proof.check("failed pages", [], traffic.failures("page"))
    proof.check(
        "bids accepted after the deploy",
        True,
        any(s.sent >= clock() - want["after_seconds"] for s in traffic.accepted()),
    )

    # A bid after the deploy reaches the page that stayed open.
    answer = await stack.bid(bidders[2], lot.auction_id, traffic.next_maximum())
    proof.check("a bid after the deploy", 201, answer.status_code if answer else None)
    price = price_text(answer.json()["price_cents"]) if answer else ""
    signal.write_text(price, "utf-8")
    try:
        out, err = await asyncio.to_thread(watcher.communicate, timeout=120)
    except subprocess.TimeoutExpired:
        watcher.kill()
        out, err = watcher.communicate()
    seen = json.loads(out) if watcher.returncode == 0 and out.strip() else {}
    proof.note(f"The open lot page: {json.dumps(seen)[:800]} {err.strip()[-800:]}")
    proof.note(
        f"It showed Reconnecting at {seen.get('reconnecting')} seconds after it opened."
    )
    proof.check(f"the open page shows the new price, {price}", True, seen.get("shows"))
    proof.check("the open page did not reload", False, seen.get("reloaded"))

    # The auction that ended during the deploy: closed once, with one set of emails.
    status = await stack.wait_closed(ending.auction_id, timedelta(seconds=60))
    proof.check(f"{ending.title}'s status", "sold", status)
    entries = await stack.entries(ending.auction_id)
    proof.check(
        "closed entries in its log",
        want["closes"],
        sum(e.kind == "closed" for e in entries),
    )
    proof.check("orders for it", 1, await stack.orders(ending.auction_id))
    deadline = await stack.now() + MAIL_WAIT
    while await stack.now() < deadline:
        mail = stack.mail_for(seller, first, second)
        if all(mail.values()):
            break
        await asyncio.sleep(1)
    await asyncio.sleep(15)
    mail = stack.mail_for(seller, first, second)
    title = ending.title
    for who, messages in mail.items():
        proof.note(
            f"Emails to {who.name}: {[m['Subject'] for m in messages if title in m['Subject']]}"
        )
    proof.check(
        "'You won' emails to the winner",
        want["emails_to_winner"],
        sum(m["Subject"] == f"You won {title}" for m in mail[second]),
    )
    proof.check(
        "'sold' emails to the seller",
        want["emails_to_seller"],
        sum(m["Subject"].startswith(f"{title} sold for ") for m in mail[seller]),
    )
    proof.check(
        "'has ended' emails to the other bidder",
        want["emails_to_runner_up"],
        sum(m["Subject"] == f"{title} has ended" for m in mail[first]),
    )
    code, said = stack.verify(await stack.log_file(ending.auction_id))
    proof.note(f"The separate verifier on {title}:\n{said}")
    proof.check(f"{title}: the separate verifier's exit code", 0, code)


if __name__ == "__main__":
    proof("deploy", deploy_)
