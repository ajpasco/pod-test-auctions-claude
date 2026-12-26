# STR-76: Order screens as drawn
Requirements: REQ-8, REQ-14
Visible: yes
Product: yes
Files: web/components/order/**, web/e2e/order.spec.ts, web/e2e/pay.spec.ts, web/e2e/unpaid.spec.ts, web/e2e/order-drawn.spec.ts
## What
- BUG-221: after a declined or abandoned payment, the buyer's order shows its status tag, its title, one line such as "Final price $780 · pay by Dec 21, 4:00 PM EST", the message and **Pay**, with no "Sold by" and no large price and deadline figures, as [Payment failed](../docs/mockup.html#b-declined) draws it. The header and photo stay (BUG-3), and **Pay** stays in view at 1280×720.
- BUG-255: the buyer's Unpaid order says "The 48 hours to pay ended on Dec 21, 4:00 PM EST. This order can’t be paid now. Admins can see how many orders an account left unpaid.", with its own time, as [Order unpaid](../docs/mockup.html#b-unpaid) draws it. Admins see a count, not the order (REQ-8 AC4).
- BUG-1: at 390 the order photo is full width, as [the order](../docs/mockup.html#b-order) draws it, with no height cap. Allan said yes to this (16:33 EST, `docs/prd.md` Founder's words), told that **Pay** then sits about 80 pixels lower and that buyers on smaller phones may have to scroll to it.
## Out of scope
The header and photo that b-declined leaves out, which the app keeps (BUG-3). The seller's order screens (BUG-4). What BUG-256's fix shows when payments stop. The header (STR-69) and the bell (STR-70).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Pay with a declined card and come back, at 1280 and 390 | works | Tag, title, "Final price $780 · pay by …", the alert and **Pay $780**, with the header and photo; no "Sold by"; matching b-declined |
| Choose **Pay**, then leave without paying | edge | The same screen |
| After a decline at 1280×720 | edge | **Pay $780** fully in view |
| An order awaiting payment, at 390 | works | The photo spans the content width, matching b-order; at 390×700 **Pay** stays in view unless the full-width photo alone pushes it out |
| The same at 1280×720 | edge | The photo as before; **Pay** fully in view |
| An order awaiting payment with no failure | edge | As before: "Sold by", the price and deadline figures and the test-mode notice, as b-order draws them |
| Payments stopped by a moved key | edge | BUG-256's message in place of **Pay**, unchanged |
| The buyer's Unpaid order, at 1280 and 390 | works | The mockup's sentence, matching b-unpaid |
| The seller's Unpaid order | edge | Unchanged |
## Notes
Needs STR-43, STR-44 and STR-45.
Closes BUG-1, BUG-221 and BUG-255: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths.
BUG-255: the locked `web/e2e/order.spec.ts:317` and `web/e2e/unpaid.spec.ts:165` pin the old sentence. Change both with `Test-change: STR-45`. New tests go in `web/e2e/order-drawn.spec.ts`.
BUG-1: the locked `web/e2e/order.spec.ts:168-177` (`Test-change: STR-43`) and `web/e2e/pay.spec.ts:116-124` and `:210-213` (`Test-change: STR-44`) require **Pay** fully in view at 390×700. Change a locked 390×700 case only where the finished page fails it because of the full-width photo, and put that failing run (command and failure line) in the `Test-change` reason. Keep every case that still passes, the 1280 cases and the one after a declined payment (`pay.spec.ts:210-213`) included, unless it fails for the same reason (Opus 5.6, for the founder, msg_f9c01b3fc2f0). Allan's yes of 16:33 EST covers the full-width photo, not dropping a check that passes.
Start this story only after BUG-256's fix has merged: that fix also changes the order page.
For the founder: "use the mockup's sentence, but later" on BUG-255 was a stand-in's word, not yours. The current sentence breaks REQ-8 AC4, so this story changes it now.
