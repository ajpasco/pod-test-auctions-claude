# BUG-84: On My listings, the focus outline runs through the price line

Severity: medium
Category: visual

Found by: .pod/reports/STR-21-qa-20261220T160140Z.md, defect 2

- Press Tab until a listing's title has focus, at 1280 or 390 pixels. The outline's bottom edge runs through the price, bids and time left, so they are hard to read.
- The mockup's link does the same, and BUG-5 lists the same fault on the mockup's cards. Only people who use the keyboard see it.

Fix: keep the outline clear of the line below it. Fix cards the same way if they have it once STR-15 has merged.
