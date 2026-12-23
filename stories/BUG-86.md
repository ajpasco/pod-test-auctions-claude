# BUG-86: Handlers turn named errors into values, against rule 26 (the cancelled-bid message is fixed)

Severity: low
Category: prd

Found by: .pod/reports/STR-24-review-20261220T160458Z.md, findings 3 and 4; .pod/reports/catalog-batch-review-20261220T195753Z.md, finding 5; .pod/reports/results-batch-review-20261223T051237Z.md, finding 2

- The PRD gives no text for a bid on a cancelled lot, so the API uses the ended message (`api/app/auctions/errors.py:32`). The bid is refused correctly. On 2026-12-20 the founder chose "This auction was cancelled." (REQ-4 AC3).
- `api/app/schemas/bids.py:13` turns an unreadable amount into 0 instead of raising, which rule 26 of `rules/fastapi.md` does not allow for. 0 is never accepted as a bid, so the person still gets the lot's range.
- Two more handlers bend rule 26 the same way, by catching a named error and carrying on with a value: `api/app/storage.py:106` stores a missing file (BUG-73), and `api/app/schemas/pages.py:12-14` uses the last page for a page number that is too large (STR-15). None misbehaves today, but the pattern is there to copy.

- STR-23 (65bc1a8) gives a bid on a cancelled lot 409 `auction_cancelled` "This auction was cancelled." (.pod/reports/STR-23-review-20261223T035817Z.md). The first bullet is fixed; the rule-26 handlers are not.

- STR-33 adds a fourth place: `api/app/log/checks.py:34-45, 77-80, 83-88, 252-256`. Three handlers catch nine named errors, including `TypeError`, `AttributeError` and `KeyError`, and carry on with a value; none re-raises, returns an error response or reports to Sentry. A coding slip inside the checks would read as "check failed" with no report. It fails safe. Narrowing the list to `_Spoiled`, `KeyError` and `IndexError`, with type guards, would also do.

Fix: give cancelled lots the message "This auction was cancelled." before STR-23 builds cancelling. Make all the handlers, `checks.py` included, follow rule 26, or ask the founder to let the rule allow a handler that turns a named, expected error into a defined value.
