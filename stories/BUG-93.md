# BUG-93: The first photo and the bid count are worked out in three places

Severity: low
Category: prd

Found by: .pod/reports/catalog-batch-review-20261220T195753Z.md, finding 6

- **First photo:** `api/app/listings/browse.py:51-62`, `api/app/listings/photos.py:82-92` and `api/app/listings/lot_view.py:85` each find it their own way. If a published lot had no ready photo, the start page would drop it but still count it, My listings would answer 500, and the lot page would fail. That cannot happen today, because photos change only on drafts. STR-22 lets a seller edit a published listing.
- **Bid count:** "1 bid" or "n bids" is written out in `lot-card.tsx:48`, `lot-dialog.tsx:45` and `my-listings.tsx:52`, outside `web/lib/format.ts`.
- **Seller:** the lot page compares account IDs, and bidding looks for bidder number 0 (`api/app/auctions/bidding.py:72`). They agree today.

Fix: use `photos.first_of` in all three places before or in STR-22, and add one bid-count function to `format.ts`.
