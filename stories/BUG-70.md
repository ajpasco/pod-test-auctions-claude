# BUG-70: No test covers removing a photo while its listing is published

Severity: low
Category: test

Found by: .pod/reports/STR-14-review-20261220T050257Z.md, finding 6

- STR-14 locks the draft while a photo is removed, so that publishing cannot lose its last photo (`api/app/listings/photos.py:136`). The review read it as correct, but no test runs the two together.

Fix: add a test that removes the last photo and publishes at the same time.
