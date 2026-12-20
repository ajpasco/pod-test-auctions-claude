# BUG-55: A photo's upload address still works after the photo is checked or removed

Severity: low
Category: prd

Found by: .pod/reports/STR-10-review-20261220T024210Z.md, finding 5

- For up to 10 minutes, the seller can send another file of any size to the same signed address (`api/app/listings/photos.py:38`). It is not checked again, and if the photo was removed nothing deletes the file.
- It needs deliberate misuse by an invited, confirmed seller. The file stays in the private bucket and the copies people see do not change. The cost is storage.

Fix: have the sweep delete originals that no unchecked photo is waiting for.
