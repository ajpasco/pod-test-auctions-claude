"""Search at scale (REQ-17 AC8, REQ-16 AC4, REQ-6 AC1 to AC4).

Seeds 100,000 listings, as `python -m app.seed --load-test` does, then k6 (load/search.js) has 10
users search the catalog through the load balancer for 60 seconds, each sending the next search as
soon as the last is answered. The searches are words from the titles, descriptions, categories and
places, lot numbers, and words with a category, a price range, another sort, another view or a later
page.

Expected: every search answered with 200, each word finds lots, each lot number its own lot, and
95% of searches answered within 1 second.
"""

from _load import INSIDE, expected, k6, machine, search_queries, seed_listings, within
from stage import Proof, Stack, proof


async def search(proof: Proof, stack: Stack) -> None:
    want = expected("search")
    proof.note(machine())
    listings = await seed_listings(stack)
    proof.note(f"The catalog holds {listings:,} listings.")
    proof.check(
        f"the catalog holds at least {want['listings']:,} listings",
        True,
        listings >= want["listings"],
    )

    queries = search_queries()
    run = k6(
        "search.js",
        {
            **INSIDE,
            "queries": queries,
            "users": want["users"],
            "seconds": want["seconds"],
        },
        minutes=10,
    )
    proof.note("k6 says:\n" + run.output)
    proof.check("k6's exit code", 0, run.exit_code)
    answers = [line for line in run.lines if line["kind"] == "search"]
    proof.note(f"Searches answered: {len(answers)}.")
    proof.check(
        "every kind of search was sent", len(queries), len({a["q"] for a in answers})
    )
    proof.check(
        "searches not answered with 200",
        [],
        sorted({queries[a["q"]]["path"] for a in answers if a["status"] != 200}),
    )
    proof.check(
        "searches that should find lots and found none",
        [],
        sorted(
            {
                queries[a["q"]]["path"]
                for a in answers
                if queries[a["q"]]["finds"] == "some"
                and a["status"] == 200
                and not a["total"]
            }
        ),
    )
    proof.check(
        "lot number searches that did not find their lot",
        [],
        sorted(
            {
                queries[a["q"]]["path"]
                for a in answers
                if queries[a["q"]]["finds"] == "lot"
                and a["status"] == 200
                and not a["has_lot"]
            }
        ),
    )
    within(proof, "searches", [a["ms"] for a in answers], want["answer_ms"])


if __name__ == "__main__":
    proof("search", search)
