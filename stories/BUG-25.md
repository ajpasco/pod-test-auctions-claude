# BUG-25: The visitor's phone menu does not list Sign in

Severity: low
Category: visual

Found by: .pod/reports/STR-3-review-20261219T204008Z.md, finding 4

- Expected: the mockup's visitor menu (`v-menu`) lists Live auctions, Verify a bid and **Sign in**.
- Actual: `web/components/site-header/site-header.tsx:34-38` leaves **Sign in** out of the menu. The header button shows at every width, so nobody loses the way in.
- The menu does not appear until a feature is ready. STR-2's locked test (`web/e2e/frame.spec.ts:45`) fixes the menu's exact links.

Fix: add **Sign in** to the visitor's menu, with a test change for the locked list of links.
