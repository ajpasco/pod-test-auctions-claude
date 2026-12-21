# BUG-4: Small alignment and spacing slips

Severity: low
Category: visual

Found by: .pod/reports/product-design-check-20261219T163446Z.md

- Phone lot dialogs: the close button sits about 12 pixels higher than the heart and pokes above the photo.
- `v-log-failed`: $460 sits about 3 pixels lower than its badge.
- `b-extended`, `b-live-receipt`: the receipt code has no label and sits tight under the row above.
- `b-cancelled`: the code and time swap sides between entries.
- `b-settings`, `s-sell`: some labels sit 2 to 4 pixels right of the rest.
- `s-order`, `s-order-wait`: the price rows run into the line above.

Batch 5 built and tested the receipt code's label (STR-25) and the log's sides, code left and time right (STR-28) (.pod/reports/bidding-batch-review-20261221T023852Z.md). The rest is still open.
