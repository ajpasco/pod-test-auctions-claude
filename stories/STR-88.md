# STR-88: Server safeguards: test mode only, a sealing key that opens the seals, no photo after the first bid, load data through the auction writers
Requirements: REQ-8, REQ-3, REQ-16, REQ-4, REQ-10, REQ-2
Visible: no
Product: yes
Files: api/app/payments/account.py, api/app/settings.py, api/app/main.py, api/app/worker.py, api/app/log/seals.py, docs/deploy.md, api/app/listings/photos.py, api/app/seed/load_test.py, api/tests/payments/test_live_key_refused.py, api/tests/log/test_seal_key_start.py, api/tests/listings/test_photo_after_first_bid.py, api/tests/test_load_seed_writers.py
## What
- BUG-388 (audit item 11): payments never run with a live-mode Stripe key, even as the first key the app uses: "payments run only in a payment provider's test mode, so no real money moves" and "Only its test mode is used." (`docs/prd.md`; REQ-8 AC1; REQ-3 AC10, "Test mode: no real money moves."). With a live key, no payment page opens and no account or mode is kept; payments stop as for a key of another account or mode (REQ-8 AC10, AC11): the buyer gets the payments-stopped answer, no order turns Unpaid, and the team's log says the key is a live-mode key. Putting back a test key restarts them, deadlines moved by the stop. `docs/deploy.md` says so beside its sandbox key.
- BUG-382 (item 16): the API and the worker refuse to start when `SEAL_KEY` cannot open the seals of the auctions not yet revealed, naming `SEAL_KEY` and saying to put back the key the backup was made with, so no bid is sealed under a second key and every live auction can still close (REQ-16 AC7; REQ-4 AC4; REQ-10 AC3). With no unrevealed seal, any valid key starts, as now. `docs/deploy.md`'s "Restore" says what the refusal means and what to do.
- BUG-129 (item 23): a photo uploaded to a published listing after its first bid never joins the lot: the photo's check holds the auction (`scheduling.hold`, as `add` does) before saving its copies, and when the hold refuses, the photo's row and files are deleted (REQ-2 AC2, an edit "that arrives after the first bid is refused"). Adding or removing a photo on an Unsold or Cancelled listing stays refused, now with tests.
- BUG-107 (item 45): `python -m app.seed --load-test` creates its auctions through `scheduling.schedule`, which opens each through `opening.open` and logs it, in transactions of about 1,000, and its closed lots through `closing.close`; it writes no row of `auctions` or `auction_bidders` itself (rule 5 of `rules/fastapi.md`; the founder: "No exception, as you recommend.", `docs/prd.md` lines 174-176). It still adds at least 100,000 listings, and a second run adds nothing (REQ-16 AC4).
## Out of scope
`api/app/auctions/scheduling.py`, `opening.py` and `closing.py`: this story calls them as they are (STR-82 changes `scheduling.py`). Bulk inserts of listings and photos in the load seed, which may stay. Rerunning STR-55's search and pages proofs on the new seed data, which the orchestrator schedules after this merges (BUG-107's "Seen again"). `bin/live-check` (STR-87).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-8 AC1: the first key the app uses is `sk_live_…`, and the winner chooses Pay | fails properly | The payments-stopped answer; no payment page is made and no account is kept (BUG-388) |
| REQ-8 AC11: the same order passes its deadline while the live key is in place | fails properly | It stays awaiting payment |
| REQ-8 AC10: a test key then replaces the live one | works | Payments restart and the deadline moves by the stop |
| REQ-8 AC10: a test key first, then a live key for the same account | fails properly | Payments stop, as `api/tests/payments/test_account.py` checks now |
| REQ-8 AC1: an `rk_live_…` restricted key first | edge | Treated as live: payments stopped |
| REQ-8 AC1: a test key first | works | The payment page opens, as now |
| REQ-16 AC7: the API and the worker start with a `SEAL_KEY` that cannot open a live auction's seals | fails properly | Neither starts; the error names `SEAL_KEY` (BUG-382) |
| REQ-4 AC4: the right key put back | works | Both start, and the auction closes on time with its maximums revealed |
| REQ-16 AC7: another valid key with no unrevealed seal | edge | Both start |
| REQ-2 AC2: an upload address asked for, a bid arrives, then the photo is uploaded | fails properly | The check holds the auction, is refused, and deletes the row and files; the lot keeps its photos (BUG-129) |
| REQ-2 AC2: a photo uploaded and checked before the first bid | works | It joins the lot, as now |
| REQ-2 AC2: adding and removing a photo on an Unsold and on a Cancelled listing | fails properly | Refused, as now |
| REQ-16 AC4: run the load seed into an empty test database | works | At least 100,000 listings; every auction has its opened entry, and every closed one its closed entry, in its log (BUG-107) |
| REQ-16 AC4: run it twice | edge | The second run adds nothing |
| REQ-10 AC5: the separate verifier on one live and one closed seeded auction's saved log | works | "Entries verified." and "Result verified." |
## Notes
Needs none.
Closes BUG-388, BUG-382, BUG-129 and BUG-107: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
No locked test is expected to change. Keep `api/tests/payments/test_account.py` (BUG-256, BUG-309) passing: it switches to a live key and expects `payments_stopped`, so the live key is stopped in `ensure`, not refused when the settings load. Keep `api/tests/listings/test_search.py:144-170` (STR-19) passing: it runs `load_test.main()` twice and uses `load_test.FIRST_NUMBER`. If either must change, stop and say which line and why.
BUG-382's own "Files this fix changes" names a new command under `bin/`; the start-up check the batch review asked for replaces it, so no `bin/` file is needed.
The load seed through the auction writers is slower; keep its test within the slow-test limit (`checks/skip-slow`) and say how long it took.
