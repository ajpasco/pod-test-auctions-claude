# STR-77: Browse, catalog, My listings and profile as drawn
Requirements: REQ-1, REQ-2, REQ-6, REQ-9, REQ-13, REQ-15, REQ-27, REQ-28, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/page.tsx, web/app/(public)/page.module.css, web/components/catalog-controls/**, web/components/featured-banner/**, web/components/my-listings/**, web/components/profile/**, web/e2e/my-listings.spec.ts, web/e2e/browse-drawn.spec.ts, web/components/order/order.tsx, web/e2e/order.spec.ts, web/e2e/unpaid.spec.ts, web/components/lot-photos/lot-photos.module.css, web/components/lot-photos/lot-photos.tsx, web/components/closed-result/**, web/components/bid-log/**
## What
- BUG-46: "Your email is confirmed. You can bid and sell." sits 26 pixels below the header, 16 on a phone, as [Browse](../docs/mockup.html#b-browse) draws it.
- BUG-233: the bad-bounds message runs across the Filters panel, under both price fields, as [Filters, bad bounds](../docs/mockup.html#b-filter-error) draws it.
- BUG-210: at 1,200 the banner stays as [Browse](../docs/mockup.html#b-browse) draws it. From 671 to 960 the current bid and countdown stay inside the copy column, clear of the photo (REQ-27 AC1).
- BUG-82: on [My listings](../docs/mockup.html#s-list) a Scheduled listing shows no bid count, such as "$900 · starts Dec 20, 7:05 PM EST" (REQ-2 AC6), and at 390 its time and zone stay on one line.
- BUG-103: the [profile](../docs/mockup.html#v-profile) has a black avatar with white initials, a semibold rating line in the text colour and 14-pixel grey captions. At 390 a long name breaks only between words, unless a word cannot fit a line.
- BUG-211: keyboard focus on the banner's **View auction**, heart and arrows shows as a light outline on the dark banner, in the light and dark settings (REQ-14 AC7). Allan said yes to this (16:33 EST). The mockup's own focus ring is dark on dark, so here the PRD wins.
- BUG-280: the buyer's and the seller's Unpaid tags show the word only, with no icon, as [Order unpaid](../docs/mockup.html#b-unpaid) and the seller's [Order unpaid](../docs/mockup.html#s-order-unpaid) draw them. Paid and Awaiting payment keep their icons. The word carries the status (REQ-14 AC7).
- BUG-281: a lot with several photos shows its place ("1 of 4") in every state, as REQ-14 AC4 says, including 320×568, 360×640 and 375×667 screens with the bid form open, and it still overlaps none of Watch, Close, Zoom or the photo buttons (BUG-147).
- BUG-282: at 670 pixels and below, a closed lot's second figure ("Closed Dec 18", or the winner) is 24 pixels, like the price beside it, as the [lot](../docs/mockup.html#v-unsold-result) draws them (`docs/mockup.html:288`).
- BUG-289: a [cancelled lot](../docs/mockup.html#b-cancelled)'s log entry reads "Cancelled · Removed by an admin" on one line at 390, as b-cancelled draws it. The entry's code stays where other entries have it (BUG-4, open on purpose).
## Out of scope
Live updates and pages on My listings and profiles (STR-63, STR-64). The header (STR-69) and the bell (STR-70). Status tags under the thumbnail at 390 (BUG-197), the focus outline on My listings (BUG-84), the late banner (BUG-119) and the Filters panel between 740 and 741 (BUG-257).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open the confirmation link, at 1280 and 390 | works | The message 26 pixels below the header at 1280 and 16 at 390, matching b-browse |
| Lowest $3,000, highest $2,600, at 1280 and 390 | works | The message spans the panel, matching b-filter-error |
| The featured Porsche at 1200 | works | The banner matching b-browse |
| The same at 671, 768, 800 and 960 | edge | Each figure (`dd`) ends inside the copy column |
| My listings, at 1280 and 390 | works | The Scheduled row has no count and its time on one line; matching s-list |
| A profile, at 1280 and 390 | works | Avatar, rating line and captions matching v-profile |
| "Maximiliana Featherstonehaugh" at 390 | edge | Breaks between the words; a word breaks only if it cannot fit a line |
| Dark setting | edge | The avatar's colours from `styles/tokens.css` |
| Tab through the banner's controls, light and dark settings, at 1280 and 390 | works | A light outline shows on each control against the dark banner |
| The buyer's and the seller's Unpaid orders, at 1280 and 390 | works | "Unpaid" with no icon, matching b-unpaid and s-order-unpaid; Paid and Awaiting payment keep theirs |
| A lot with four photos, 320×568, 360×640 and 375×667, signed in, bid form open | edge | "1 of 4" is visible and overlaps none of Watch, Close, Zoom or the photo buttons; the check fails if the place is hidden |
| A closed lot at 670, 600 and 390, and at 1280 | works | Both figures 24 pixels at 670 and below, 32 at 1280, matching the mockup |
| Lot 1302, removed by an admin, at 390 and 1280 | works | "Cancelled · Removed by an admin" is on one line, matching b-cancelled; the entry's code is where other entries have it |
## Notes
Needs STR-8, STR-21, STR-46, STR-66, STR-67, STR-73 and STR-76.
Closes BUG-46, BUG-233, BUG-210, BUG-82, BUG-103, BUG-211, BUG-280, BUG-281, BUG-282 and BUG-289: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths. BUG-210 also at 671 and 800. BUG-280: both the buyer's and the seller's Unpaid orders, against b-unpaid and s-order-unpaid. BUG-281: the lot at 320×568, 360×640 and 375×667 with the bid form open, against v-lot. BUG-282: a closed lot at 390 and 1280, against v-unsold-result. BUG-289: lot 1302 at 390 and 1280, against b-cancelled.
BUG-281 and BUG-282 (Opus 5.6 for the founder, msg_43f2f558cfcd): their new checks go in `web/e2e/browse-drawn.spec.ts`. No locked test changes: STR-73's `web/e2e/lot-drawn.spec.ts:219` only skips the place when hidden, and no locked test pins the closed figure's size. Any other locked change goes to the founder first.
BUG-280's locked tests (Opus 5.6 for the founder, msg_8d71bf660b4e): `Test-change: STR-43` in `web/e2e/order.spec.ts` (`:315`, `:321`) and `Test-change: STR-45` in `web/e2e/unpaid.spec.ts` (`:112`), for Unpaid only. They still require the word "Unpaid" and now no icon. Paid and Awaiting payment keep their one-icon checks. No other locked check changes.
BUG-82: the locked `web/e2e/my-listings.spec.ts:89` expects "0 bids" on the Scheduled row. Change it with `Test-change: STR-21`, citing REQ-2 AC6. New tests go in `web/e2e/browse-drawn.spec.ts`; `featured.spec.ts:447` measures only the `dl`.
STR-63 and STR-64 also change `my-listings` and `profile`; whichever builds second merges onto the other.
BUG-210: the mockup draws no screen between 671 and 960; its CSS would overflow there the same way, so this story follows REQ-27 AC1 at those widths.

BUG-289 (Opus 5.6 for the founder, msg_3b30f28cbb88): in this batch because the approved mockup draws it at 390; it stays low and the entry's code does not move (BUG-4). Its check goes in `web/e2e/browse-drawn.spec.ts`. The label is in `web/components/bid-log/log-entry.tsx:105`; STR-73 changed bid-log before this story.
