# BUG-54: A very large photo could exhaust the worker's memory

Severity: medium
Category: prd
Workaround: give the worker at least 2 GB of memory.

Found by: .pod/reports/STR-10-review-20261220T024210Z.md, finding 4

- Pillow's default limit lets through about 179 million pixels. Turning such a photo upright and converting it can take about 1.4 GB (`api/app/listings/photos.py:231`).
- The same process will close auctions. If it is killed, the photo is still unchecked, so the sweep tries it again.
- It needs a photo of roughly 100 megapixels or more in under 10 MB. It is worked out from the code, not measured.

Fix: set a lower pixel limit, or state the worker's memory in `docs/deploy.md`. Do it before the first release.

Also, from .pod/reports/selling-batch-review-20261220T053425Z.md, finding 7: BUG-52, BUG-54 and BUG-57 matter more together. The check task has no limit on tries, and it runs in the process that opens auctions and sends emails. Fix BUG-52 and BUG-54 before the first release, and stop retrying a photo after a set number of failures.
