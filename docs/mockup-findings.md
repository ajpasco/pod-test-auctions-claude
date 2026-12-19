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
- From `design-check` round 1, all Severity: low:
  - `b-browse` | 390 | Sort drops alone to the line under Filters.
  - `b-search` | 390 | The filters fill the first screen, so the one matching lot starts about 660 pixels down.
  - `b-menu` | 1280 | The open menu runs about 50 pixels past the avatar and the page's right edge.
  - `v-browse` | 1280 | The category chips start 4 pixels right of the heading and cards.
  - `s-sell` | 390 | The Category and Length arrows sit against the right border, and their text starts further in than other fields' text.
  - `v-log`, `b-cancelled` | 1280 and 390 | Times wrap onto two or three lines, and each Matches badge drops under its amount.
  - `v-log-live` | 1280 | The log stops at bid 44 of 47 with no sign of the earlier bids.
  - `b-mybids-empty`, `s-list-empty` | 1280 | The heading sits about 190 pixels left of where it is on the filled page.
  - `b-settings` | 1280 | Delete account reads as part of the email settings.
  - `a-log` | 1280 | A 1:15 PM entry sits above a 1:18 PM one, while older days follow below.
  - `b-order` | 1280 | The order page has no header and no item photo.

## Design checks

- Cards or tiles with no job: not found.
- Oversized headings: not found. The 58-pixel banner title is the founder's size.
- Decorative gradients: not found. The banner's fade keeps its text readable, as the founder's spec asks.
- One layout on every screen: not found.
- At 390, a main action beyond thumb reach or squeezed desktop navigation: not found.

Also measured, with no finding: sideways scrolling, links to missing sections, requests to other sites, script errors, text contrast in light and dark, and 4, 3 and 2 columns at 1280, 768 and 390.
