# BUG-18: Short header links are narrower than 44 pixels

Severity: low
Category: prd
Status: fixed

Found by: .pod/reports/STR-2-review-20261219T193715Z.md, finding 1

- The links in `web/components/site-header/site-header.module.css:26-34` are 44 pixels high but have no minimum width. "Sell" comes to about 41 pixels. REQ-14 AC7 asks for at least 44. STR-2 QA measured 41.9 pixels.
- Nothing shows it today, because no real feature is ready. STR-10 marks Sell ready, so its screen check at 1280 should then fail, and its `Files:` leave out the header.

Fix: add `min-width: 44px` and centre the text. Do it before STR-10.

Fixed in pull request #22 (d9d59bc).
