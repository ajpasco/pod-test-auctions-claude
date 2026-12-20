# BUG-78: Processing one listing photo makes four storage clients

Severity: low
Category: core-flow
Workaround: none needed. The photo is still processed and deleted correctly, only more slowly.

Found by: .pod/reports/BUG-73-fix-20261220T134047Z.md, "Same mistake nearby"

- `_make_copies` and `_delete_files` in `api/app/listings/photos.py` make four storage clients per photo. This is the mistake BUG-73 fixed in the sample data.
- BUG-73 measured about 2.0 seconds for 48 clients, so four cost roughly 0.2 seconds per photo. That is worked out from BUG-73's numbers, not measured here.

Fix: use one storage client for each photo's whole job.
