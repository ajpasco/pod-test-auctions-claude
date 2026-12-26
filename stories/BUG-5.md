# BUG-5: Controls that look different between states

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/product-design-check-20261219T163446Z.md and .pod/reports/product-prd-check-20261219T163319Z.md

- `parts`: a focused card's outline cuts across the price line.
- `b-search`: the chosen category moves to second place in the row.
- `b-filter-error` at 390: the price fields stack, but sit side by side on the browse page.
- `b-closed-list` at 1280: the search hint is cut off. Use "Search closed".
- `b-mybids` at 390: time left breaks across two lines.
- `b-rate-error`: it asks for stars, but shows numbered boxes.
- `s-errors`: Add photos becomes a small button and the Start choice is missing.
- `s-list`: only one title is underlined as a link.
- `a-accounts`: emails use the typeface kept for receipt codes.

Batch 5 (STR-18, STR-19) built and tested the category row, the price fields and "Search closed" (.pod/reports/bidding-batch-review-20261221T023852Z.md). The rest is still open.

Fixed by STR-49, PR #124 (901098c, 2026-12-25): emails on the Accounts page use the normal typeface, and the e2e test checks it.

The a-accounts item came from a design check; the approved mockup now decides it, so STR-75 sets Accounts emails in the monospaced face (Opus 5.6 for the founder, msg_8202a9b08cab, under the founder's mockup rule of 2026-12-25). This bug stays fixed.

Batch review finding 1 (.pod/reports/release-prep-batch-review-20261226T162101Z.md): Allan accepted this locked-test change at the batch 14 merge on 2026-12-26, "lets just accept" (relayed by Opus 5.6, msg_a75809c86f26), answering a question that named it with the other two: the monospaced emails on the admin Accounts page (BUG-5, STR-75), the phone Filters panel that is no longer a pop-up (BUG-292) and the Unpaid tag without its icon (BUG-280).
