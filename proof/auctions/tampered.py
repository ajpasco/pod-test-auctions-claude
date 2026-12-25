"""Tampered log (REQ-17 AC5, REQ-10).

An auction closes with two bids, and its log verifies. Then the first bid's revealed maximum is
changed directly in the database, with the local-only tamper command. Expected: the lot page's
**Verify result**, in a real browser through a front end, and the separate verifier, on the file the
API serves, both fail and name that bid.
"""

import json
from datetime import timedelta

from stage import Proof, Stack, expected, proof


async def tampered(proof: Proof, stack: Stack) -> None:
    want = expected("tampered")
    seller = await stack.account("Tamper Seller")
    first = await stack.account("Tamper Bidder One")
    second = await stack.account("Tamper Bidder Two")
    lot = await stack.lot(seller, "Tampered proof lot", ends_in=timedelta(seconds=15))
    for who, cents in ((first, 150_00), (second, 210_00)):
        answer = await stack.bid(who, lot.auction_id, cents)
        proof.check(f"{who.name}'s bid", 201, answer.status_code if answer else None)
    # Bids in the last 2 minutes extend it, so it closes about 2 minutes after the second.
    status = await stack.wait_closed(lot.auction_id, timedelta(minutes=3))
    proof.check("the auction's status after the close", "sold", status)

    code, output = stack.verify(await stack.log_file(lot.auction_id))
    proof.note("Before the change, the separate verifier says:\n" + output)
    proof.check(
        "the verifier's exit code before the change", want["verifier_exit_before"], code
    )

    changed = stack.tamper(lot.number, "maximum", "1", "205")
    proof.note(changed)

    code, output = stack.verify(await stack.log_file(lot.auction_id))
    proof.note("After the change, the separate verifier says:\n" + output)
    proof.check(
        "the verifier's exit code after the change", want["verifier_exit_after"], code
    )
    proof.check("the verifier names the entry", True, want["failed_at"] in output)

    page = stack.page_check(lot.number, lot.title)
    proof.note(
        "After the change, the lot page shows:\n"
        + json.dumps(page, indent=2, ensure_ascii=False)
    )
    proof.check("the page's result", want["page"], page.get("name"))
    proof.check("the page's explanation", want["page_says"], page.get("alert"))
    proof.check(
        "the page's bid log names the entry", want["failed_at"], page.get("logAlert")
    )
    marked = [entry.split(" ")[:2] for entry in page.get("marked", [])]
    proof.check(
        "the entries the bid log marks", want["marked"], [" ".join(m) for m in marked]
    )


if __name__ == "__main__":
    proof("tampered", tampered)
