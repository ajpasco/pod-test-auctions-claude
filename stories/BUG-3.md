# BUG-3: Some pages lose the Lotline header or item photo

Severity: low
Category: visual

Found by: .pod/reports/product-design-check-20261219T163446Z.md

- `v-join-expired`, `v-check`, `v-confirm-expired`, `v-reset-expired`: no Lotline name, though people arrive from an email.
- `b-confirming`, `b-declined`: no header or item photo, unlike the order page.
- `b-menu`, `v-menu`: the header loses its links and search while the menu is open (unsure).

The `v-reset-expired` part is settled: STR-5 gave that page the Lotline header.

Re-rated 2026-12-25 by `guides/defects.md` as written (Allan's GO, msg_e64a36a38ad4): unchanged, low. A mockup flaw: the app shows the header on v-confirm-expired, where the mockup has none (`.pod/screenshots/STR-8/qa-expired-phone.png`, `.pod/screenshots/STR-8/qa-mockup-v-confirm-expired-phone.png`). Left open, not copied into the app.
