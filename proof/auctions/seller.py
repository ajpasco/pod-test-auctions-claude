"""Seller bids on their own item (REQ-17 AC3, REQ-16 AC1).

The seller sends bids straight to the API, with a valid session and CSRF token, as a script would,
not through a page. Expected: each is refused, and nothing is added to the log.
"""

from datetime import timedelta

from stage import Proof, Stack, expected, proof


async def seller(proof: Proof, stack: Stack) -> None:
    want = expected("seller")
    owner = await stack.account("Proof Seller")
    other = await stack.account("Proof Bidder")
    lot = await stack.lot(owner, "Seller proof lot", ends_in=timedelta(hours=1))
    # One honest bid first, so the log has a bid as well as its opening.
    answer = await stack.bid(other, lot.auction_id, 150_00)
    proof.check("the other bidder's bid", 201, answer.status_code if answer else None)

    before = await stack.entries(lot.auction_id)
    file_before = await stack.log_file(lot.auction_id)
    row_before = await stack.row(lot.auction_id)
    for n, cents in enumerate((150_00, 200_00, 1_000_000_00), 1):
        for copy, address in enumerate(stack.api_copies, 1):
            answer = await stack.bid(owner, lot.auction_id, cents, api=address)
            proof.check(
                f"the seller's bid {n} of ${cents // 100:,} sent to API copy {copy}",
                want["refusal"],
                stack.refusal(answer),
            )
    after = await stack.entries(lot.auction_id)
    proof.check("log entries added", want["entries_added"], len(after) - len(before))
    row_after = await stack.row(lot.auction_id)
    proof.check(
        "bids added to the auction",
        want["bids_added"],
        row_after["bid_count"] - row_before["bid_count"],
    )
    proof.check(
        "the price is unchanged",
        row_before["current_price_cents"],
        row_after["current_price_cents"],
    )
    file_after = await stack.log_file(lot.auction_id)
    proof.check(
        "the public log file's entries are unchanged",
        file_before["entries"],
        file_after["entries"],
    )
    code, output = stack.verify(file_after)
    proof.note("The separate verifier says:\n" + output)
    proof.check("the separate verifier's exit code on the live log", 0, code)


if __name__ == "__main__":
    proof("seller", seller)
