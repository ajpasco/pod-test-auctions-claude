role: prd-check
story: product
provider: claude
model: claude-opus-5-5
effort: medium
sandbox: read
started: 2026-12-19T16:33:19Z
finished: 2026-12-19T16:34:39Z
exit: 0
tokens: input=10 cached=226676 cache_write=181168 output=10840
turns: 64
cost_usd: 1.71
verdict: pass
commits:
tests:
screenshots:
---
This was a recheck of the 22 problems in the 16:18 `prd-check` report. All 22 are fixed in `docs/prd.md`, `docs/mockup.html` or both, wherever the user sees them. Four low problems remain, all new or left over from those fixes.

I read both files in full and viewed 48 screenshots: 31 at 390 and 17 at 1280, covering the redrawn screens. The other fixes were judged from source.

**Remaining, low**

1. **REQ-11 AC3, Assumptions (`founder`)**
Severity: low
Category: prd
Cause: erasing an invited address from the admin log once the invite is used or expires is a privacy choice the founder did not make. It is in AC3 and the privacy table, but not under Assumptions.
Fix: list it under "For the founder to confirm".

2. **REQ-10 AC9 and REQ-4 AC6: verifying an Unsold lot**
Severity: low
Category: prd
Cause: an Unsold lot now offers **Verify result**, but AC9 says a closed result shows a winner, a final price and maximums, which that lot lacks. The button in `v-unsold` leads nowhere.
Fix: say in AC9 that an Unsold result shows the checks and "No bids, so there is no winner."

3. **Card focus outline (`parts`, 390 and 1280)**
Severity: low
Category: visual
Cause: the outline around a focused card title runs through the price line. This confirms the open entry in `docs/mockup-findings.md`.
Fix: move the outline inward, or add space above the price.

4. **`b-closed-list` at 1280: search hint cut off**
Severity: low
Category: visual
Cause: "Search closed auctions" is too long for the field and loses its last letter.
Fix: shorten it to "Search closed", like "Search scheduled" in `b-scheduled-list`.

**Fixed: PRD**

- 1: REQ-2 AC2 carries the exception for Live listings.
- 2: admin log entries point to accounts and show "Deleted user". `a-log` draws this.
- 3: a suspended seller's Live listings continue and Scheduled ones are cancelled. This is in REQ-11 AC6, Assumptions and `a-suspend`.
- 4: admins can't open orders.
- 5: the expired confirmation link has a criterion and a screen.
- 6: moving through photos and zoom are specified and drawn.
- 16 to 18: the missing choices are under Assumptions, and REQ-1 AC5 says a reset ends the pause.
- 19: the Unsold lot is specified and drawn, apart from item 2 above.

**Fixed: mockup**

- 7: `v-receipt` marks the receipt's entry in the log.
- 8: visitors and bidders get the same browse controls, including Closed.
- 9: visitor and admin menus are drawn, with admin sign-out and links both ways.
- 10 and 11: all the named lot states use the full lot layout with a close button. The heart is clear of it at 390.
- 12 and 13: locked fields look locked. `s-edit` has **Add photos** and the start time.
- 14: the named links have 44px targets in the source.
- 15: the banner opens on the Porsche, and a lighter red is defined for dark backgrounds.
- 20 to 22: the failed log entry is marked, `b-raise` shows the time left, and the small layout points are corrected.

**For the founder at the next stop**

These are already under Assumptions: what happens to a suspended seller's listings, no admin access to orders, bidders seeing their own maximum before the close, and a password reset signing out every session. Add item 1 above.

**Not checked, for the orchestrator**

- Dark mode: every screenshot I viewed is light. `docs/mockup-findings.md` reports dark contrast as measured with no finding.
- Keyboard order, Escape, focus on live controls and reduced motion in a browser.
- The 741 to 960 layout: no screenshots were supplied. `docs/mockup-findings.md` reports three columns at 768.
- Geist: the mockup has no font file, so the screenshots may show the device's font.
