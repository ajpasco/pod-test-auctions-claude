# BUG-95: Receipt codes in the bid log are not in a monospaced font

Severity: medium
Category: prd
Status: fixed

Found by: .pod/reports/STR-28-review-20261220T215244Z.md, finding 2; .pod/reports/bidding-batch-review-20261221T023852Z.md, finding 4

- The mockup draws receipt codes with `.mono` (`--mono: "Geist Mono", ui-monospace, …`), and REQ-10 AC6 asks for a monospaced code. The bid log shows them in the body font (`web/components/bid-log/bid-log.module.css:28`, `web/components/bid-log/log-entry.tsx:17`), so the hex codes are harder to read and compare.
- Cause: `styles/tokens.css` has no mono token and `styles/fonts` holds only Geist. Rule 13 of `rules/nextjs.md` forbids a literal font-family, and `tokens.css` was outside STR-28's Files.
- The receipt's code is not monospaced either (`web/components/copy-code/copy-code.module.css:21-26`). REQ-10 AC6 asks for a "copyable, monospaced field". Same cause.

Fix: add Geist Mono and a `--mono` token to `styles/tokens.css`, then use it for every receipt code.

Re-rated 2026-12-25 by `guides/defects.md` as written (Allan's GO, msg_e64a36a38ad4): visual to prd, severity unchanged. REQ-10 AC6 asks for a "copyable, monospaced field"; there is still no monospaced token (`web/styles/tokens.css`, `bid-log.module.css:28`, `copy-code.module.css`).
