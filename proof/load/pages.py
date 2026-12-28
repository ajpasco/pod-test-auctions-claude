"""Page speed (REQ-16 AC4, REQ-17).

With the 100,000 listings of the search proof in the catalog, k6 (load/pages.js) has 10 users load
the main pages through the load balancer in front of both front ends for 60 seconds, each loading
the next page as soon as the last has come in full: browse, a search, a category, the closed view,
a lot with bids, a seller's profile, the verify page and sign in for a visitor, and a bidder's bids,
watchlist, listings, settings and the sell form, signed in.

Expected: every page answered with 200, and 95% of the loads of each page within 2 seconds.
"""

from datetime import timedelta

from _load import INSIDE, expected, k6, machine, main_pages, seed_listings, within
from stage import Proof, Stack, proof


async def pages(proof: Proof, stack: Stack) -> None:
    want = expected("pages")
    proof.note(machine())
    listings = await seed_listings(stack)
    proof.note(f"The catalog holds {listings:,} listings.")

    # A live lot with bids, from a seller with a profile, and a bidder who has bid and watches.
    seller = await stack.account("Pages Seller")
    bidder = await stack.account("Pages Bidder")
    rival = await stack.account("Pages Rival")
    lot = await stack.lot(seller, "Pages proof lot", ends_in=timedelta(days=1))
    for who, maximum in ((bidder, 150_00), (rival, 200_00), (bidder, 300_00)):
        answer = await stack.bid(who, lot.auction_id, maximum)
        proof.check(
            f"{who.name}'s bid of {maximum} cents on the lot",
            201,
            None if answer is None else answer.status_code,
        )
    answer = await stack.http.put(
        f"{stack.api}/api/auctions/{lot.auction_id}/watch", headers=bidder.headers
    )
    proof.check("the bidder watches the lot", True, answer.status_code < 300)

    chosen = main_pages(lot.number, seller.user_id, bidder.headers["Cookie"])
    run = k6(
        "pages.js",
        {**INSIDE, "pages": chosen, "users": want["users"], "seconds": want["seconds"]},
        minutes=10,
    )
    proof.note("k6 says:\n" + run.output)
    proof.check("k6's exit code", 0, run.exit_code)
    loads = [line for line in run.lines if line["kind"] == "page"]
    proof.note(f"Pages loaded: {len(loads)}.")
    proof.check("every page was loaded", len(chosen), len({p["p"] for p in loads}))
    proof.check(
        "pages not answered with 200",
        [],
        sorted({chosen[p["p"]]["name"] for p in loads if p["status"] != 200}),
    )
    for n, page in enumerate(chosen):
        within(
            proof,
            f"loads of {page['name']} ({page['path']})",
            [p["ms"] for p in loads if p["p"] == n],
            want["load_ms"],
        )


if __name__ == "__main__":
    proof("pages", pages)
