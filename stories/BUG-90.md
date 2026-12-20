# BUG-90: The sample bids slow each sample-data load again

Severity: low
Category: test

Found by: .pod/reports/STR-24-review-20261220T182016Z.md, findings 2 and 3

- Since STR-24, a load into an empty database places 240 bids one by one through the real bidding code (`api/app/seed/bids.py:65`). BUG-73 had cut a load to about 0.5 seconds.
- Measured on 2026-12-20, three runs each, with the start of the stand-in for R2 included: 2.6 to 2.9 seconds into an empty database, and 1.2 to 1.5 into one already loaded. Before STR-24 those two differed by only about 0.1 seconds (.pod/reports/BUG-73-qa-20261220T141112Z.md), so the bids cost about 1.5 seconds a load.
- GitHub's test job took 13m 36s on pull request #39 and 14m 31s on #40, which added STR-24. That is one run each, and the times vary.
- A local database loaded before STR-24, where a sample seller has since placed 20 bids, makes `bin/sample-data` stop with the "too fast" refusal (`api/app/auctions/bidding.py:165`). Real bids are counted correctly.

Fix: keep using the real bidding code, but place each lot's bids in one transaction, or load the finished rows from a saved copy. Give the count of recent bids an upper time bound.
