# BUG-93: The first photo and the bid count are worked out in three places

Severity: low
Category: prd

Found by: .pod/reports/catalog-batch-review-20261220T195753Z.md, finding 6; .pod/reports/bidding-batch-review-20261221T023852Z.md, finding 6; .pod/reports/results-batch-review-20261223T051237Z.md, finding 4

- **First photo:** `api/app/listings/browse.py:51-62`, `api/app/listings/photos.py:82-92` and `api/app/listings/lot_view.py:85` each find it their own way. If a published lot had no ready photo, the start page would drop it but still count it, My listings would answer 500, and the lot page would fail. That cannot happen today, because photos change only on drafts. STR-22 lets a seller edit a published listing.
- **My bids** (STR-39) is a new copy: `api/app/auctions/my_bids.py:75-81` uses `photos.first_of`, which can leave a listing out, and `MyBidOut.photo` is required (`api/app/schemas/my_bids.py:14`), so the page would answer 500 for that bidder. Photos are locked from the first bid, so it needs a listing left with no ready photo just before that bid.
- **Bid count:** "1 bid" or "n bids" is written out in `lot-card.tsx:48`, `lot-dialog.tsx:45` and `my-listings.tsx:52`, outside `web/lib/format.ts`.
- **Seller:** the lot page compares account IDs, and bidding looks for bidder number 0 (`api/app/auctions/bidding.py:72`). They agree today.
- Batch 5 added more copies, and they already differ:
  - **Typed dollars to cents:** two parsers. The bid form's (`web/components/bid-form/amount.ts:7`) takes a space after `$` and refuses unsafe numbers; the filter's (`web/components/catalog-controls/view.ts:71`) does neither.
  - **Status names:** "Sold", "Unsold" and "Cancelled" are spelled out in `web/components/lot-card/lot-card.tsx:14, 60` and `web/components/bid-log/bid-log-dialog.tsx:9`, beside the existing `StatusTag`.
  - **Bid count wording:** three more copies, including `web/components/bid-log/bid-count.tsx:25` and `web/components/profile/profile.tsx:7`.

Fix: use `photos.first_of` in all three places before or in STR-22, and add one bid-count function to `format.ts`, one dollars-to-cents parser in `web/lib/` and one status map.
