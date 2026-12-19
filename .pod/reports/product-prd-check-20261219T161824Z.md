role: prd-check
story: product
provider: claude
model: claude-opus-5-5
effort: medium
sandbox: read
started: 2026-12-19T16:18:24Z
finished: 2026-12-19T16:21:16Z
exit: 0
tokens: input=12 cached=393602 cache_write=189305 output=21458
turns: 68
cost_usd: 2.02
verdict: changes
commits:
tests:
screenshots:
---
This was a first, full check; there is no earlier `prd-check` report. The PRD covers the founder's files closely: every journey has requirements, the worked examples add up, the must-haves are answered, and all 14 emails are drawn. I found 15 medium and 7 low problems, none high or critical.

I read all of the mockup source and viewed 50 of the 204 screenshots. The other screens were judged from source and `docs/mockup-findings.md`.

**PRD: medium**

1. **REQ-2 AC2 contradicts an assumption**
Severity: medium
Category: prd
Cause: AC2 keeps the founder's rule that a seller can edit until the first bid. The assumption, `s-preview` and `s-edit` lock the starting price, start time and length once the listing is Live. A test written from AC2 would fail the app as drawn.
Fix: add the exception to AC2, pointing to the assumption, as REQ-3 AC5 does. Keep it on the founder's list to confirm.

2. **REQ-15 AC2 contradicts REQ-11 AC3**
Severity: medium
Category: prd
Cause: deletion erases the email and display name, but the admin log can't be edited and holds both. `a-log` shows "Invited marcus.oyelaran@example.com" and "Suspended Harbor Clockworks".
Fix: have log entries point to the account and show "Deleted user" after deletion. Say what happens to an invited email address, and to names typed into reasons.

3. **REQ-11 AC6: a suspended seller's own listings**
Severity: medium
Category: prd
Cause: the PRD says a suspended account's accepted bids stand. It does not say whether its Live listings continue or its Scheduled ones start, which affects other bidders.
Fix: add it under Assumptions as a question with a recommendation, then state the answer in AC6.

4. **REQ-8 AC8 and the privacy table: admin access to orders**
Severity: medium
Category: prd
Cause: admins can open any order and see the fee. The founder's files do not ask for this, no journey uses it, no admin order screen is drawn, and it is not under Assumptions.
Fix: remove admin access, or ask the founder. If they say yes, add the journey step and the screen.

5. **REQ-1: expired email confirmation link**
Severity: medium
Category: prd
Cause: the 24-hour limit appears only under Assumptions. No criterion says what a used or expired link shows, and no screen draws it. Invite and reset links have both.
Fix: add the limit, message and **Send again** button to REQ-1 AC3, and draw the state.

6. **REQ-2 and REQ-14 AC4: photos 2 to 8 and zoom**
Severity: medium
Category: prd
Cause: a listing can have eight photos, but nothing says how a bidder sees any after the first. Every lot screen shows one photo with no way to move on. The zoomed view is not drawn either.
Fix: state how photos are moved through, and draw a lot with several photos and the zoomed view.

**Mockup: medium**

7. **Receipt for a closed auction (JRN-6 step 4, REQ-10 AC6)**
Severity: medium
Category: visual
Cause: checking the Technics receipt in `b-verify`, or a code in `v-verify`, opens `v-result`. That screen never says the receipt was found. `v-log` shows no codes or fingerprints and marks no entry, so a bidder can't confirm their bid after the close.
Fix: draw the closed receipt found, with its entry identified in the log.

8. **Browse controls (REQ-6 AC2, JRN-6 step 1)**
Severity: medium
Category: visual
Cause: `v-browse` has no price, status or Closed control, so a visitor has no drawn way to reach closed auctions. `b-browse` has a Filters button but no category row. `b-closed-list` has no header or filters.
Fix: use one set of controls for both roles, including Closed, and show it on the closed list.

9. **Visitor and admin menus**
Severity: medium
Category: visual
Cause: only the bidder's menu is drawn. At 390, a visitor reaches **Verify a bid**, and an admin reaches every admin page, through a menu that is not shown. No admin sign-out is drawn, nor a way between the admin pages and the rest of the app.
Fix: draw both menus, with sign-out and the link to the admin pages.

10. **Open lots in the small dialog (REQ-14 AC4)**
Severity: medium
Category: visual
Cause: I confirm the finding in `docs/mockup-findings.md` for `b-leading`, `b-outbid`, `b-reconnect`, `b-scheduled`, `b-won`, `b-unconfirmed` and `b-suspended`. `b-cancelled` and `b-invalid` have the same problem. `b-reconnect`, `b-suspended` and `b-invalid` also have no close button, so a phone user has no visible way out.
Fix: draw these states in the `b-lot` layout, with its close button.

11. **`b-lot` at 390: heart covered**
Severity: medium
Category: visual
Cause: confirmed in the screenshot. The close button hides the heart, so the lot can't be watched from its own page.
Fix: move one of them so both are clear, at least 8px apart.

12. **Disabled fields look editable (`parts`, `s-edit`)**
Severity: medium
Category: visual
Cause: there is no disabled style for fields. The locked starting price and length in `s-edit` look the same as the fields that can be changed.
Fix: add a disabled field style and use it in both places.

13. **`s-edit` has no way to add photos (REQ-2 AC2)**
Severity: medium
Category: visual
Cause: a photo can be removed but not added, so removing the only one leaves the listing invalid. The start time is also missing, though the note says "times are fixed".
Fix: add **Add photos** and the locked start time.

14. **Touch targets under 44px (REQ-14 AC7)**
Severity: medium
Category: visual
Cause: I confirm the finding on card titles. The same applies to the bid count link, which opens the bid log, the seller link, **Compare with the public copy**, and the title links in `b-mybids` and `s-list`.
Fix: give each a 44px target.

15. **`b-browse` banner order (REQ-6 AC7)**
Severity: medium
Category: visual
Cause: confirmed. It opens on the Rolex. The founder's spec opens on the Porsche, which also has the most bids. The Rolex's 12m 30s is white in the banner, though REQ-5 AC4 turns it red below 15 minutes.
Fix: open on the Porsche, and define a readable red for countdowns on the dark banner.

**Low**

16. **Maximum bids, privacy table (`founder`)**
Severity: low
Category: prd
Cause: the founder's table says "No one until the close". The PRD says "Only the bidder until the close". `idea/mockup-spec.md` needs this change, but it is not listed.
Fix: add it under Assumptions.

17. **REQ-1 AC5 and AC7, sign-in (`founder`)**
Severity: low
Category: prd
Cause: the pause message offers a password reset, but no criterion says a reset ends the pause. Ending every session after a reset is a choice the founder did not make, and it is not listed.
Fix: state the first in AC5 and list the second under Assumptions.

18. **Other choices missing from Assumptions**
Severity: low
Category: prd
Cause: these have no source in the founder's words:
   - a reason is required to suspend, restore or remove a rating (REQ-11 AC1)
   - a cancelled listing keeps its page and can't be reopened (REQ-2 AC7)
   - the increment comes from the second-highest maximum (REQ-3 AC3)
   - payment emails go to both buyer and seller, and the unpaid email can be turned off (REQ-7)
Fix: list them.

19. **REQ-4 AC6: closed with no bids**
Severity: low
Category: prd
Cause: it asks for a winning price and a winner, which an Unsold lot does not have. The Unsold card in `b-closed-list` opens the sold Technics lot.
Fix: say what an Unsold lot shows, and draw it.

20. **`v-mismatch` opens the wrong log**
Severity: low
Category: visual
Cause: **View bid log** opens the Technics log, where every entry matches. REQ-10 AC11 marks the failed entry.
Fix: show a log with the failed entry marked.

21. **`b-raise` has no time left (REQ-3 AC10)**
Severity: low
Category: visual
Cause: the review step must show it, and `b-review` does.
Fix: add it.

22. **Small layout points**
Severity: low
Category: visual
Cause:
   - `b-outbid` at 390: the notice touches the left edge (confirmed).
   - `b-browse`: "Page 1 of 3" sits under four lots (confirmed).
   - `parts`: its title promises card states, but none are drawn.
   - Menu items and checkbox rows have no 8px gap.
   - From source, the category row clips the outer part of the 6px focus ring, because its padding is 4px.
   - Some spacing (6, 10 and 14px) is off the 4/8 scale. The founder's own 14, 22 and 26px values are fine.
Fix: correct each one.

**Checked, no problem found**

- Palette, banner, corner sizes and column counts match the founder's spec. The dark button text and darker red are listed under Assumptions.
- There are four type sizes, one icon set and nothing loaded from other sites.
- Form fields have visible labels and inline errors. Icon buttons and images have names.
- My estimate for button text on `#F44223` is about 4.8:1, which passes.

**Not checked, for the orchestrator**

- Dark mode: the screenshots I viewed are all light. `docs/mockup-findings.md` reports dark contrast as measured.
- Keyboard order, Escape, focus on real controls, and reduced motion in a browser.
- The 741 to 960 layout: no screenshots were supplied. `docs/mockup-findings.md` reports three columns at 768.
- Geist: the mockup has no font file, so the screenshots may show the device's font.
