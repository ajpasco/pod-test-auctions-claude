# BUG-52: A corrupt HEIC photo stays on "Adding photo" and is never refused

Severity: medium
Category: prd
Workaround: remove the photo.

Found by: .pod/reports/STR-10-review-20261220T024210Z.md, finding 1

- Steps: add a HEIC whose picture data is corrupt, or a JPEG whose EXIF block is cut to under 8 bytes.
- Expected: the file is deleted and the picker shows "Use JPEG, PNG or HEIC files up to 10 MB."
- Actual: the check task fails with an error it does not catch (`api/app/listings/photos.py:234`), so the photo stays on "Adding photo" and the sweep starts the task again every minute. It is read from the installed libraries, not reproduced.

Fix: also catch `EOFError`, `RuntimeError` and `struct.error` by name, and add a corrupt HEIC to the wrong-file test. That test file is locked by STR-10, so the commit needs `Test-change:` and `Why:`. Do it before the first release.

Also, from .pod/reports/selling-batch-review-20261220T053425Z.md, finding 7: BUG-52, BUG-54 and BUG-57 matter more together. The check task has no limit on tries, and it runs in the process that opens auctions and sends emails. Fix BUG-52 and BUG-54 before the first release, and stop retrying a photo after a set number of failures.
