# BUG-50: The same test and API helpers are written again in each story

Severity: low
Category: test

Found by: .pod/reports/members-batch-review-20261220T000604Z.md, finding 7

- `runSql` and `checkScreens` are copied in five browser test files. The signed-in headers are built in three API test files and `add_admin` in two.
- `web/lib/api/admin-log.ts`, `email-confirmations.ts`, `email-settings.ts` and `invites.ts` each repeat the client, `no-store` and REQ-12's 10 seconds. Three form stylesheets repeat `.narrow` and `.actions`.
- No wrong behaviour. The test files are locked, so sharing the helpers needs a test change in each.

Fix: move each helper to one shared place before more stories copy them.

Also, from .pod/reports/selling-batch-review-20261220T053425Z.md, finding 8: four more browser test files copy `runSql` and `checkScreens`, which makes nine copies of each. The `Seller` class and the `sessions` fixture are each in two API test files. The wrong-file message is written in `api/app/schemas/listing_photos.py`, `api/app/listings/rules.py` and `web/components/photo-picker/photo-picker.tsx`.

Also, from .pod/reports/selling-batch-review-20261220T115427Z.md, finding 9: the hash of an email is written in both `api/app/accounts/password_reset.py:42` and `api/app/accounts/sign_in.py:48`.
