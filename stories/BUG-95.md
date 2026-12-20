# BUG-95: Receipt codes in the bid log are not in a monospaced font

Severity: medium
Category: visual

Found by: .pod/reports/STR-28-review-20261220T215244Z.md, finding 2

- The mockup draws receipt codes with `.mono` (`--mono: "Geist Mono", ui-monospace, …`), and REQ-10 AC6 asks for a monospaced code. The bid log shows them in the body font (`web/components/bid-log/bid-log.module.css:28`, `web/components/bid-log/log-entry.tsx:17`), so the hex codes are harder to read and compare.
- Cause: `styles/tokens.css` has no mono token and `styles/fonts` holds only Geist. Rule 13 of `rules/nextjs.md` forbids a literal font-family, and `tokens.css` was outside STR-28's Files.

Fix: add Geist Mono and a `--mono` token to `styles/tokens.css`, then use it for every receipt code.
