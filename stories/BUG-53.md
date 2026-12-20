# BUG-53: A photo download cut off partway can delete a good photo

Severity: medium
Category: prd
Workaround: add the photo again.

Found by: .pod/reports/STR-10-review-20261220T024210Z.md, finding 3

- If storage closes the connection cleanly partway through a download, the worker gets a short file with no error (`api/app/storage.py:80`). It then treats the photo as broken, deletes the upload and marks it refused.
- A reset or a timeout raises an error and is tried again. It is read from the code, not reproduced.

Fix: compare the bytes read with the answer's `ContentLength`, and raise `StorageError` when they are short. Fix it with BUG-52.
