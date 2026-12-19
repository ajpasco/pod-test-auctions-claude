# BUG-1: Review bid and Pay start low on the screen

Severity: medium
Category: visual

Found by: .pod/reports/product-design-check-20261219T163446Z.md (unsure, from the mockup)

- `b-lot` at 390: Review bid starts about 720 pixels below the dialog's top, so it may be off screen on smaller phones.
- `b-order` at 1280 and 390: the item photo pushes Pay to about 805 and 700 pixels down.

Check both in the built app at real window heights. If the button is off screen, make the photo smaller.
