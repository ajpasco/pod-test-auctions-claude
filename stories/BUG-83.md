# BUG-83: The README's list of what is built omits My listings and accepting bids

Severity: low
Category: prd

Found by: .pod/reports/STR-21-review-20261220T155857Z.md, finding 4; .pod/reports/STR-24-review-20261220T182016Z.md, finding 4

- The "So far the repository holds" sentence (`README.md:7`) does not name My listings. Line 47 describes it, so nobody is misled for long.
- It does not name accepting bids either, which STR-24 added to the API. The same paragraph says endpoints not yet built answer 501.

Fix: add both, with the other stories of batch 4, once they have merged.
