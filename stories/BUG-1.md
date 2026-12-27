# BUG-1: Review bid and Pay start low on the screen

Severity: medium
Category: visual
Status: fixed

Found by: .pod/reports/product-design-check-20261219T163446Z.md (unsure, from the mockup)

- `b-lot` at 390: Review bid starts about 720 pixels below the dialog's top, so it may be off screen on smaller phones.
- `b-order` at 1280 and 390: the item photo pushes Pay to about 805 and 700 pixels down.

Check both in the built app at real window heights. If the button is off screen, make the photo smaller.

Batch 5 (STR-25) built and tested the Review bid part: at 390×700 Review bid ends inside the dialog (.pod/reports/bidding-batch-review-20261221T023852Z.md). Still open: Pay on `b-order`.

Phase 2 (.pod/reports/product-design-check-20261223T235438Z.md, unsure): REQ-24 AC1 and AC4 put four rows of bid history before the bid form at every width, so at 390 Review bid now ends about 1,121, 1,186 and 1,270 pixels down in `b-lot`, `b-leading` and `b-outbid`, and Pay in `b-won` is as low. That order is the founder's; it is a question at the PRD stop (2026-12-23).

Re-rated 2026-12-25 by `guides/defects.md` as written (Allan's GO, msg_e64a36a38ad4): unchanged, medium. The Pay part is fixed: STR-44 made the order photo at most 240 px wide (`web/components/order/order.module.css:6-9`), so Pay is in view at 390. That is now a difference from the mockup, which draws the photo full width at 390 (`.pod/screenshots/STR-44/qa-awaiting-phone.png` against `.pod/screenshots/rerate/b-order-390.png`, a render of the current mockup). Whether the full-width photo is a mockup flaw is for Allan.

Allan (2026-12-25, 16:33 EST, msg_866dcff91794): "yes to both.  i am leaving for an hour". The question: "Should the Claude team make the order photo full width on phones like the mockup, and make the keyboard outline on the dark banner light so it can be seen?" So at 390 the order photo is full width, as the mockup draws it, with no height cap; Allan was told Pay then sits about 80 pixels lower and buyers on smaller phones may have to scroll to it. Built in STR-76 (order screens).

REQ-24 AC1 and AC4 (the bid history before the bid form at every width) replace this bug's Review bid part on phones: at 390 by 700, Review bid, Sign in or Send again is reached by scrolling inside the lot dialog (Opus 5.6 for the founder, msg_826a1683750c, under the founder's delegation of 2026-12-24; STR-65 changes the checks). Its status and rating stay.
