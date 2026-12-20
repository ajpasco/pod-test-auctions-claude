# BUG-80: No test checks that each sample lot shows its own photo

Severity: low
Category: test

Found by: .pod/reports/BUG-67-review-20261220T144731Z.md, finding 2

- Since BUG-67, a sample photo's stored name includes its drawing (`api/app/seed/listings.py:240-243`). The photo tests check only that each file is a WebP image, so they would still pass if the screen print showed a guitar.
- The fix agent checked the photos by hand, and the code is right today.

Fix: test that each sample lot's stored photo is made from its own drawing, with files from an earlier load still in place.
