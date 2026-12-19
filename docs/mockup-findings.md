# Mockup findings

Rendered 2026-12-19 in headless Chromium at 1280 and 390 wide without script, again with script, and at 768 for the column count. All 102 sections were captured and viewed. Category for each: visual.

## Findings

- `b-lot` | 390 | The close button covers the heart (36 by 32 pixels of overlap), so a phone user cannot watch the lot from its page. | Severity: medium
- `b-leading`, `b-outbid`, `b-reconnect`, `b-scheduled`, `b-won`, `b-unconfirmed`, `b-suspended` | 1280 and 390 | These show an open lot in the small dialog, without the description, location or zoom, and all but `b-scheduled` without the photo. REQ-14 AC4 and `b-lot` put an open lot in the two-column dialog, with the photo on the left. | Severity: medium
- `b-browse` | 1280 and 390 | The banner opens on the Rolex. `idea/mockup-spec.md` opens on the Porsche, and REQ-6 AC7 orders by most bids, which is also the Porsche (47). | Severity: medium
- `b-browse` | 1280 and 390 | Filter and sort are two buttons with no category row, while `v-browse` has a category row and a sort list for the same page. | Severity: medium
- `v-browse`, `b-browse`, `b-closed-list`, `v-profile` | 1280 and 390 | Lot titles are the link to the lot and are 20 to 42 pixels high, under the 44-pixel minimum. | Severity: medium
- `b-outbid` | 390 | The outbid notice touches the left edge of the screen but not the right. | Severity: low
- `b-browse` | 1280 and 390 | It says "Page 1 of 3" under 4 lots; REQ-6 AC4 shows 24 to a page. | Severity: low

## Design checks

- Cards or tiles with no job: not found.
- Oversized headings: not found. The 58-pixel banner title is the founder's size.
- Decorative gradients: not found. The banner's fade keeps its text readable, as the founder's spec asks.
- One layout on every screen: not found.
- At 390, a main action beyond thumb reach or squeezed desktop navigation: not found.

Also measured, with no finding: sideways scrolling, links to missing sections, requests to other sites, script errors, text contrast in light and dark, and 4, 3 and 2 columns at 1280, 768 and 390.
