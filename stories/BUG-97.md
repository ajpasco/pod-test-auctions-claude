# BUG-97: The bid log's count can disagree with its entries, and the spec names a field saved logs lack

Severity: low
Category: prd

Found by: .pod/reports/STR-28-review-20261220T215244Z.md, findings 4 and 5 (set aside)

- `api/app/log/public_log.py:54-68` reads the bid count from the auction row and the entries in a second statement, both under READ COMMITTED. A bid saved between the two can make the log read "Showing bids 48 to 29 of 47." Reopening the log corrects it.
- `docs/spec.md:340` says saved logs carry a `code` field, as `idea/lotline-1268.json` does. The saved shape (`SavedLogOut` in `api/app/schemas/bid_logs.py`, matching `web/lib/verify/types.ts`) has none. The code can be worked out from `data.bid` and `hash`.

Fix: read the count and the entries in one snapshot. Bring the spec line into line with the saved shape in the next planning pull request.
