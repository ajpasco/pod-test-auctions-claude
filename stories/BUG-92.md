# BUG-92: Small gaps on the lot page and My listings

Severity: low
Category: prd

Found by: .pod/reports/STR-16-review-20261220T191233Z.md, findings 3 to 7; .pod/reports/catalog-batch-review-20261220T195753Z.md, finding 4

- Odd addresses such as `/lots/1308.0` and `/lots/0x51c` open lot 1308 (`web/lib/api/lots.ts:28`). Only published lots can open. QA confirmed `/lots/1308.0`.
- If a card's lot were gone, the general "Page not found" would replace the catalog instead of "Lot not found" (`web/app/(public)/@dialog/(.)lots/[lot]/page.tsx`). Published lots stay published, so this should not happen today.
- If a bidder's first bid is saved while the lot is being read, the API can call them "outbid" for a moment (`api/app/listings/lot_view.py:104-138`). No page shows this yet. STR-25 will.
- A lot past its end still shows Live, "0s" and "The next bid must be ..." until STR-32 closes auctions (`web/components/bid-panel/bid-panel.tsx:19-35`). The API refuses a late bid. My listings does the same (`web/components/my-listings/my-listings.tsx:67`), while the start page leaves the lot out, so one lot reads three ways. Sample lot 1304 gets there 12.5 minutes after a load.
- The start time is split at its comma outside `web/lib/format.ts` (`web/components/lot-dialog/lot-dialog.tsx:94`), which rule 12 of `rules/nextjs.md` does not allow. The text shown is right.

Fix: accept only plain lot numbers, read the bidder and the auction in one snapshot before STR-25 shows the standing, and move the split into `format.ts`.

Batch 5 (STR-25) built the one-snapshot read of the bidder and the auction, and an ended lot now shows "This auction has ended." with no form (.pod/reports/bidding-batch-review-20261221T023852Z.md). Still open: plain lot numbers only, and the start time's split in `format.ts`.
