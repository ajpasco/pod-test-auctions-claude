# STR-77: Browse, catalog, My listings and profile as drawn
Requirements: REQ-1, REQ-2, REQ-6, REQ-9, REQ-13, REQ-15, REQ-27, REQ-28, REQ-14
Visible: yes
Product: yes
Files: web/app/(public)/page.tsx, web/app/(public)/page.module.css, web/components/catalog-controls/**, web/components/featured-banner/**, web/components/my-listings/**, web/components/profile/**, web/e2e/my-listings.spec.ts, web/e2e/browse-drawn.spec.ts, web/components/order/order.tsx, web/e2e/order.spec.ts, web/e2e/unpaid.spec.ts
## What
- BUG-46: "Your email is confirmed. You can bid and sell." sits 26 pixels below the header, 16 on a phone, as [Browse](../docs/mockup.html#b-browse) draws it.
- BUG-233: the bad-bounds message runs across the Filters panel, under both price fields, as [Filters, bad bounds](../docs/mockup.html#b-filter-error) draws it.
- BUG-210: at 1,200 the banner stays as [Browse](../docs/mockup.html#b-browse) draws it. From 671 to 960 the current bid and countdown stay inside the copy column, clear of the photo (REQ-27 AC1).
- BUG-82: on [My listings](../docs/mockup.html#s-list) a Scheduled listing shows no bid count, such as "$900 · starts Dec 20, 7:05 PM EST" (REQ-2 AC6), and at 390 its time and zone stay on one line.
- BUG-103: the [profile](../docs/mockup.html#v-profile) has a black avatar with white initials, a semibold rating line in the text colour and 14-pixel grey captions. At 390 a long name breaks only between words, unless a word cannot fit a line.
- BUG-211: keyboard focus on the banner's **View auction**, heart and arrows shows as a light outline on the dark banner, in the light and dark settings (REQ-14 AC7). Allan said yes to this (16:33 EST). The mockup's own focus ring is dark on dark, so here the PRD wins.
- BUG-280: the buyer's and the seller's Unpaid tags show the word only, with no icon, as [Order unpaid](../docs/mockup.html#b-unpaid) and the seller's [Order unpaid](../docs/mockup.html#s-order-unpaid) draw them. Paid and Awaiting payment keep their icons. The word carries the status (REQ-14 AC7).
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
## Notes
Needs STR-8, STR-21, STR-46, STR-66, STR-67 and STR-76.
Closes BUG-46, BUG-233, BUG-210, BUG-82, BUG-103, BUG-211 and BUG-280: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths. BUG-210 also at 671 and 800. BUG-280: both the buyer's and the seller's Unpaid orders, against b-unpaid and s-order-unpaid.
BUG-280's locked tests (Opus 5.6 for the founder, msg_8d71bf660b4e): `Test-change: STR-43` in `web/e2e/order.spec.ts` (`:315`, `:321`) and `Test-change: STR-45` in `web/e2e/unpaid.spec.ts` (`:112`), for Unpaid only. They still require the word "Unpaid" and now no icon. Paid and Awaiting payment keep their one-icon checks. No other locked check changes.
BUG-82: the locked `web/e2e/my-listings.spec.ts:89` expects "0 bids" on the Scheduled row. Change it with `Test-change: STR-21`, citing REQ-2 AC6. New tests go in `web/e2e/browse-drawn.spec.ts`; `featured.spec.ts:447` measures only the `dl`.
STR-63 and STR-64 also change `my-listings` and `profile`; whichever builds second merges onto the other.
BUG-210: the mockup draws no screen between 671 and 960; its CSS would overflow there the same way, so this story follows REQ-27 AC1 at those widths.
