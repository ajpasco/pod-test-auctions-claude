# BUG-25: The visitor's phone menu does not list Sign in

Severity: high
Category: visual
Status: fixed

Found by: .pod/reports/STR-3-review-20261219T204008Z.md, finding 4

- Expected: the mockup's visitor menu (`v-menu`) lists Live auctions, Verify a bid and **Sign in**.
- Actual: `web/components/site-header/site-header.tsx:34-38` leaves **Sign in** out of the menu. The header button shows at every width, so nobody loses the way in.
- The menu does not appear until a feature is ready. STR-2's locked test (`web/e2e/frame.spec.ts:45`) fixes the menu's exact links.

Fix: add **Sign in** to the visitor's menu, with a test change for the locked list of links.

Re-rated 2026-12-25 by `guides/defects.md` as written (Allan's GO, msg_e64a36a38ad4): low for now. Sign in is missing from the visitor's menu in code (`site-header.tsx`, `web/lib/features/`) and the mockup's v-menu draws it (`.pod/screenshots/STR-2/qa-mockup-v-menu-390.png`). No screenshot of the built visitor menu at 390 exists, and item 5 counts only with both, so QA must capture one; with it, this is high. STR-69 (the header as the founder drew it) changes this menu, so the fix can go there.

Captured 2026-12-25 (.pod/reports/BUG-25-qa-20261225T213046Z.md, on story/BUG-25): high, visual. Item 5, "A part the mockup draws is missing", at 390, with both screenshots cited: the built visitor menu lists only "Live auctions" and "Verify a bid" (`.pod/screenshots/BUG-25/qa-app-v-menu-390.png`), where the mockup's v-menu lists Auctions, Verify a bid and Sign in (`.pod/screenshots/BUG-25/qa-mockup-v-menu-390.png`). At 1280 the menu is hidden and Sign in shows in the header, as drawn. Fixed in batch 14 by its own fix (Opus 5.6, for the founder, msg_89180a1f37f2). "Auctions" and the shield icon belong to STR-69.
