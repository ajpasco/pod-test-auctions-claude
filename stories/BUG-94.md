# BUG-94: A local database loaded before batch 4 is wrong, and the README does not say to replace it

Severity: low
Category: prd
Workaround: name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`.

Found by: .pod/reports/catalog-batch-review-20261220T195753Z.md, finding 7

- Such a database gains a second Eames chair, keeps "Theo Lind" as the seller of every lot, no longer gets its old lots' photos put back, and can stop `bin/sample-data` with the "too fast" refusal (BUG-67, BUG-79, BUG-90).
- `README.md:49` gives the workaround only as a way "to see all 12 again".
- Local sample data only.

Fix: say in the README that a database loaded before this batch needs replacing. Use a new one for the batch demo.
