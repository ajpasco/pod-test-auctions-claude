# BUG-96: Save log may fail in Safari

Severity: medium
Category: core-flow
Workaround: save the log in another browser, such as Chrome or Firefox.

Found by: .pod/reports/STR-28-review-20261220T215244Z.md, finding 3 (set aside: under 70% likely)

- `web/components/save-log/save-log.tsx:31` frees the file's address right after the click. WebKit, iOS Safari included, has been reported to fail downloads freed straight away. Save log passes in Chromium; nobody has tried WebKit yet.

Fix: free the address after a short delay, and try Save log in WebKit.
