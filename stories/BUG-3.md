# BUG-3: Some pages lose the Lotline header or item photo

Severity: low
Category: visual

Found by: .pod/reports/product-design-check-20261219T163446Z.md

- `v-join-expired`, `v-check`, `v-confirm-expired`, `v-reset-expired`: no Lotline name, though people arrive from an email.
- `b-confirming`, `b-declined`: no header or item photo, unlike the order page.
- `b-menu`, `v-menu`: the header loses its links and search while the menu is open (unsure).

The `v-reset-expired` part is settled: STR-5 gave that page the Lotline header.
