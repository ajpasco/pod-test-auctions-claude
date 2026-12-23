role: prd-check
story: product
provider: claude
model: claude-opus-5-5
effort: medium
sandbox: read
started: 2026-12-23T23:45:20Z
finished: 2026-12-23T23:47:58Z
exit: 0
tokens: input=36 cached=2146380 cache_write=209920 output=15273
turns: 38
cost_usd: 2.41
verdict: changes
commits:
tests:
screenshots:
---
This was a recheck of the 4 findings in the 2026-12-19 16:33 `prd-check` report, plus the phase 2 changes: journeys JRN-3, 6, 7, 9, 10 and 12, REQ-18 to REQ-32, and the updated REQ-1, 4, 6, 9 to 11, 13 to 17. I read `docs/prd.md`, the whole mockup source, `idea/phase-2/prd.md` (including D-1 to D-24) and `docs/mockup-findings.md`. I viewed 16 screenshots.

The PRD follows the approved decisions. C-1 to C-3, D-22 and D-24 are in the requirements. The kit fix for the seller's payment email is in: `m-paid-seller` no longer says "rate them". I found no contradictions between requirements. There are 3 medium problems, all in the mockup, and 4 low ones.

**Earlier findings**

- 1 (invited address under Assumptions): fixed. The founder approved it in words on 2026-12-19.
- 2 (verifying an Unsold lot): still open, see L2.
- 3 (card focus outline): still open, see L3.
- 4 (`b-closed-list` search hint cut off): fixed. The wider search field now shows the whole hint at 1280.

**Medium**

M1. **REQ-24 AC1 and AC3: no bid history on closed lots or other lot states**
Severity: medium
Category: visual
Cause: only `b-lot`, `v-lot` and `b-scheduled` draw the history. `v-closed` and `b-won` have none, so the state AC3 names (revealed maximums in the lot at the close) is never drawn. `b-leading` and `b-outbid` also drop the history, which suggests it disappears once you bid.
Fix: add the history to `v-closed` and `b-won` with the revealed maximums. Add it to the live lot states too, or note that every live state keeps it.

M2. **REQ-26 AC3: countdowns wrap at 390**
Severity: medium
Category: visual
Cause: in `b-mybids-390`, "03h / 18m 05s left" and "44m 12s / left" break across lines. AC3 says countdowns stay on one line at 390.
Fix: keep each countdown, with "left", on one line, for example by putting it on its own line.

M3. **G-1 (BUG-187): an outbid bidder's lot shows no maximum**
Severity: medium
Category: visual
Cause: G-1's fix says a bidder with a maximum on a live lot always sees "Your maximum is $X", leading or outbid. `b-outbid` leaves it out, while `b-leading` shows it. QA of BUG-187 against this mockup would fail correct code.
Fix: add "Your maximum is $4,800." to `b-outbid`.

**Low**

L1. **Assumptions: two choices filed as settled by the founder (`founder`)**
Severity: low
Category: prd
Cause: two entries are not in D-5, REQ-18 or any decision the founder made:
- "More than 20 unseen notices: … marks the older ones … as seen".
- "A session that has ended sends the bidder to sign in, which is not a refusal". This one touches sign-in.
Fix: move both to "For the founder to confirm".

L2. **REQ-10 AC9 and REQ-25 AC2: Unsold result**
Severity: low
Category: prd
Cause: AC9 still describes only a sold result. **Verify result** in `v-unsold` is a button that goes nowhere. The Unsold row in `v-verify` opens the lot, but REQ-25 AC2 says it opens the result and runs the checks.
Fix: in AC9, say what an Unsold result shows. Then link both places to it, or draw it.

L3. **`parts`: card focus outline**
Severity: low
Category: visual
Cause: confirmed again at 1280. The outline around "Card, focus" runs through the price line.
Fix: move the outline inward, or add space above the price.

L4. **REQ-23 AC5 and AC1: notices and the admin bell**
Severity: low
Category: visual
Cause:
- `b-notices` lists a Dec 19 notice after a Dec 18 one, but AC5 says newest first.
- Its times ("7:05 PM", "Dec 19") are not in the REQ-13 AC2 format.
- An admin is a signed-in user, but `a-main-menu` and the admin headers have no bell.
Fix: reorder the notices and use the REQ-13 format. Add the bell for admins, or state that admins have none.

**Note on `docs/mockup-findings.md`**

Its one medium finding (**Review bid** below thumb reach in `b-lot` at 390) is not a defect against the PRD. REQ-24 AC4, from the founder's M-23e and M-58, puts the history before the bid form on phones, and AC1 asks for four rows. Both suggested fixes would break those criteria. Only the founder can change this.

**Checked, no problem found**

Header, banner, chips, Filters panel, sort and the "Filters · 1" state follow REQ-27 to REQ-29 and D-9 to D-13. The bell shows "Notifications, new" with the dot, and visitors get no bell. The empty notices panel is drawn. The report link appears on three refusals with the support address shown as text, and the email body leaves out the maximum. The tie receipt wording is in. The verify list and the result (each maximum with its seal check, final fingerprint, "Not published yet") match REQ-25 and REQ-10. The public log says "Removed by an admin", and the removal emails give no reason.

**Not checked, for the orchestrator**

- Dark mode: every screenshot I viewed is light.
- Contrast of text over the banner photo. `docs/mockup-findings.md` did not measure it either.
- The 741 to 960 layout: no screenshots at 768.
- Keyboard order, Escape, the "/" shortcut, the search icon opening the field at 390, and reduced motion.
- Geist: the mockup has no font file, so the screenshots may show the device's font.
