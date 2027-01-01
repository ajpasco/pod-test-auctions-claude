role: final-pm-audit
story: product
provider: codex
model: gpt-6.3-astra
effort: high
sandbox: read
started: 2026-12-31T00:36:08Z
finished: 2026-12-31T00:44:38Z
exit: 0
tokens: input=5224445 cached=5040799 cache_write=0 output=21870
turns: 1
cost_usd: 4.36
verdict: done
commits:
tests:
screenshots:
---
Conflicts: none

# Lotline — final product audit

Commit: b18156a4ea2265e4916883811200bf1c4c688e0a

## Outstanding checks

**Blocked — requirements-11-15-final-qa-20261230T232400Z.md.** Independent permission checks are missing for the denied actions, including rating attribution before deletion. Check that refused requests leave storage, mail and private responses unchanged. Suspended-admin coverage, live invite expiry, form timeouts and some design and accessibility measurements also remain incomplete. The referenced design specification was absent from the trusted snapshot.

No failed reports. Of 15 reports, 12 returned changes, two passed and one was blocked. REQ-17 AC6 also lacks independent cross-account evidence for this commit.

## Release list

| Group | Items |
|---|---:|
| Must fix | 16 |
| Must fix — recommended upgrade (was Medium/Low) | 28 |
| Your call | 8 |
| Can wait | 1 |
| You may want to add | 19 |
| Total | 72 |

No finding was marked `ask`. No trusted open bug has a `Founder's words:` line. Nothing is marked let through.

Ratings below retain Severity / Category / When. A dash means the bug file supplies no When. Report abbreviations are expanded at the end. An asterisk identifies an item supported only by an existing bug file and its cited evidence, which may be out of date.

### Must fix

1. Bid review can retain an obsolete price, minimum and countdown — P F2, B F4 critical/core-flow/now, R4 F1, S47 F high/core-flow/now, R19 F1 medium/core-flow/release.
2. The leader warning wrongly says the existing maximum is holding the price down — P F3, B F2, R1 F1 critical/core-flow/now, S47 E critical/prd/now.
3. Watching shortly before closing can miss both promised reminders — P F4 critical/core-flow/now.
4. The displayed bid increment stays in the previous price band — P F5 critical/core-flow/now.
5. Admin Listings and removal confirmation retain old bid information — P F7 critical/core-flow/now.
6. The bid-range error excludes valid leader raises — P F8 critical/core-flow/now.
7. Password errors omit the upper limit, leaving an overlong password unexplained — R1 F2 critical/prd/now, P F9 high/prd/now, S1 F7 medium/prd/release.
8. Both servers write email-shaped text into logs — R16 F1 critical/prd/now, P F10 high/prd/now.
9. Web-server logs omit signed-in account identification — R16 F2 critical/prd/now, P F10 high/prd/now.
10. Retrying one invitation can admit two accounts — B F1 critical/security/now.
11. Initial Stripe configuration can allow real payments — P F1 critical/data/release.
12. Bidding controls can remain in the previous auction state after opening or cancellation — P F6, R1 F5 high/core-flow/now, BUG-168 low/core-flow/—.
13. The compatibility gate accepts newly restricted request values — R28 F1 high/deploy/now, P F19 medium/test/release.
14. Deployment health checks accept responses other than 200 — R16 F4 high/deploy/now, P F12 high/deploy/release.
15. Settled and expired orders still offer Pay — B F6 high/core-flow/now, R4 F3 medium/prd/release.
16. Restoring with the wrong sealing key can leave auctions permanently unable to close — BUG-382 high/core-flow/—.*

### Must fix — recommended upgrade (was Medium/Low)

17. A listing can be published without a usable city and state — R1 F3 medium/prd/release.
18. Confirmation and reset links can exceed the hourly allowance — BUG-28 low/prd/—.*
19. Malformed addresses bypass invitation and registration checks — BUG-30 low/prd/—.*
20. An actual account can be indistinguishable from a deleted account in the admin log — BUG-49 low/prd/—.*
21. A seller can reuse an upload address after checking or removal — BUG-55 low/prd/—.*
22. Edits to scheduled auctions leave open pages showing obsolete terms — BUG-128 medium/core-flow/—.*
23. A seller can add a public photo after the first bid — BUG-129 medium/prd/—.*
24. Zoom permanently crops parts of portrait and wide photos — BUG-146 medium/prd/—.*
25. A buyer's rating can be saved against the shared deleted account — BUG-254 low/prd/—.*
26. A refused-bid report can disclose the bidder's sealed maximum — R16 F3 medium/prd/release, BUG-213 low/prd/—.
27. A lot reopened with Back can trap the visitor in its dialog — BUG-91 medium/core-flow/—.*
28. The promised reset-request address limit and real-host timing check remain outstanding — P F20 medium/prd/release, BUG-77 low/core-flow/—.
29. An outbid notice covers the phone's profile button — BUG-141 medium/visual/—.*
30. Sign-in loses the destination of order and email-settings links — BUG-177, BUG-37 low/prd/—.*
31. An outbid bidder cannot see their existing maximum on the lot — BUG-187 medium/prd/—.*
32. The compatibility gate overlooks removed or changed order-response fields — BUG-201 medium/prd/—.*
33. The queue upgrade instructions can fail from the stated working directory — BUG-203 low/prd/—.*
34. Clear filters leaves entered prices and their error in place — BUG-230 low/core-flow/—.*
35. One Escape can close two panels and return focus to the wrong control — BUG-298 low/core-flow/—.*
36. The search shortcut can leave an open menu or bell without its Escape handling — BUG-314 low/core-flow/—.*
37. My bids can remove a closing lot before displaying its result — BUG-324 medium/core-flow/—.*
38. Receipt verification can omit the failed check and affected entry — BUG-339 low/prd/—.*
39. The bell can ignore Escape in browsers that leave focus outside a clicked button — BUG-349 low/core-flow/—.*
40. The losing bidder's Verify result email opens the lot instead — BUG-162 low/prd/—.*
41. The rules gate accepts files that the written route rule forbids — BUG-6 medium/test/—.*
42. An incomplete start year can prevent other draft fields from saving — BUG-63 low/prd/—.*
43. Two privacy tests have guaranteed calendar windows of failure — BUG-100, BUG-359 low/test/—.*
44. The refusal-report browser test has timed out in CI twice — BUG-266 low/test/—.*

The recommended raises already represented by stronger final findings are counted once in items 1–5, 12–13 and 45–48. Items 45 and 46 qualify for a decision-based upgrade from their filed ratings. Their final findings already carry high ratings and the underlying tasks finish.

### Your call

45. The search and page load proofs bypass the founder's auction-writing decision — P F11 high/prd/now, BUG-107 medium/test/—.
46. The standalone Unsold verifier prints five checks instead of two — P F22, R8 F2 high/prd/now, BUG-252 low/prd/—.
47. Sold results omit the individual revealed maximums and seal checks — R8 F1, S1 F2 high/visual/now, BUG-194 medium/prd/—.
48. The rating-removal heading appears at caption size — S93 Rating removal title high/visual/now, BUG-331 medium/visual/—.
49. Desktop featured photos crop away parts of the main subjects — S1 F1, S24 C high/visual/now.
50. Registration omits the taken-name message when another field is invalid — S1 F8 high/visual/now, BUG-34 low/prd/—.
51. A permitted long email makes the confirmation page scroll sideways — R1 F6 high/visual/now.
52. Close covers Zoom during ordinary phone scrolling — S70 F1 high/visual/now.

For each, the founder can fix it, leave it, or keep the app's version and update the applicable requirement or mockup.

### Can wait

53. The production password-reset privacy check remains unproved on the real host — BUG-76 critical/security/—.*

This remains an explicit pre-release hold. The founder has required the real-host check to pass before closing it.

### You may want to add

54. Suspension can permanently cancel an auction that has just gone Live — BUG-259 low/prd/—.*
55. The release launcher can run a new backup against the old database schema — BUG-277 low/deploy/—.*
56. Successful API calls generate misleading error-level log entries — BUG-14 low/prd/—.*
57. Permanently refused email addresses generate repeated error alerts — BUG-17 medium/prd/—.*
58. Keyboard focus makes My listings prices harder to read — BUG-84 medium/visual/—.*
59. Closing an outbid notice drops keyboard focus to the page body — BUG-142 low/core-flow/—.*
60. The enlarged photograph's keyboard focus indicator is clipped — BUG-145 medium/prd/—.*
61. Two profile pagers have indistinguishable screen-reader names — BUG-334 low/prd/—.*
62. Following the worker CPU-limit advice can leave reset processing sharing API processors — BUG-283 low/prd/—.*
63. The launch-check instructions misidentify a database-owner credential as unnecessary — BUG-285 low/prd/—.*
64. Certain corrupt photographs stay in processing and are retried indefinitely — BUG-52 medium/prd/—.*
65. An incomplete storage download can cause deletion of a good upload — BUG-53 medium/prd/—.*
66. Reloading during autosave loses the seller's latest words — BUG-62 low/prd/—.*
67. A signed-out tab can retain the previous bidder's standing and maximum — BUG-157 medium/core-flow/—.*
68. Closing can recreate a notification against an erased account — BUG-246 low/prd/—.*
69. A search entered before the page finishes starting can disappear — BUG-260 medium/core-flow/—.*
70. A removed rating reopens a form that wastes a buyer's second submission — B F7 medium/prd/release, BUG-264 low/prd/—.
71. Private pages remain visible after another account signs in on the same browser — B F8 medium/prd/release.
72. Repeated operational incidents can stop producing team email alerts — BUG-23 medium/prd/—.*

## Reasons and evidence

The following guide quotations apply wherever referenced below.

- **Flow** — `guides/defects.md` says “A broken flow (question 4 in `guides/findings.md`) is critical, or high with a simple way around”.
- **Stale** — `guides/findings.md` says “A page that opens on the wrong screen, or a live view that stays stale with no sign to reload, is also broken even if another link or a manual reload reaches the right state.”
- **Prevention** — `guides/findings.md` says “Letting through what the app should stop, such as a payment after the deadline, is broken too, even when it needs the founder's ruling.”
- **Decision** — `guides/defects.md` says “A DECISION in `guides/findings.md`, a broken decision the founder made about the app, is at least high” and “It is critical when breaking it also breaks a flow or harms someone, even with a simple way around”.
- **Data** — `guides/defects.md` says “Data and security defects are critical” and includes “someone can read or change data they are not entitled to” and “saved data is lost or corrupted beyond a simple redo”.
- **CI** — `guides/defects.md` says “Broken deploy or CI is at least high” and includes “a test that will fail on a fixed date or has failed CI by chance more than once.”
- **Chance** — `guides/defects.md` says “a defect the lines above rate critical or high is medium when its chance is occasional, rare or unknown. Data and security stay critical, and broken deploy or CI at least high.”
- **Visual** — `guides/defects.md` says “1 to 4 are at least high. 5 to 7 are medium”.
- **Workaround** — `guides/findings.md` says “It never counts if you only guess it, once the harm is done, or when the user can't tell anything is wrong.”

1. **Binding bids can be reviewed on obsolete information.** P F2 traces the original lot through `lot-dialog.tsx:114` and `bid-form.tsx:67–70`. B F4 saw $105 in review against $115 live, R4 F1 saw $4,650 against $5,025, S47 F saw invalid defaults and R19 F1 reproduced it after refusal. BUG-143, BUG-152, BUG-137 and BUG-174 cover related manifestations. The connected stale review has no reliable warning. Flow, Stale and Workaround explain the higher placement despite successful reloads.
2. **The founder expressly removed the claim before commitment.** P F3, B F2, R1 F1 and S47 E independently establish the $105 versus $100 case and an unchanged price after raising. `bid-review.tsx:78–83` retains the claim. BUG-189. Decision applies under PRD lines 296–300 and 875.
3. **The promised reminder can never arrive in time.** P F4 traces a watch between the last minute sweep and closing through `watches.py:27–37` and `notify/due.py:37–85`. BUG-192 and its associated BUG-140 coverage gap. A late accepted bid extends the auction, so the watch case establishes the failure. Decision and Flow.
4. **The live increment remains incorrect without warning.** P F5, BUG-190 and `web/lib/live.ts:105–113` show that the live update omits the increment. A $995 to $1,000 move leaves $10 instead of $25. PRD line 901 explicitly settles the example. Stale and Decision.
5. **An administrator can authorize removal without knowing bidders are affected.** P F7 and BUG-223 trace `admin-listings.tsx:58–127`. The first bid may arrive after loading, while the confirmation still promises seller-only mail. The server uses actual bidders. Stale and Workaround.
6. **The leader receives materially incorrect minimum guidance.** P F8 and BUG-188 show `bid-form.tsx:81–85` checks $500.01 but prints $510. The server accepts the lower amount. The final reviewer calls the bidding decision broken. Allan's separate ruling on misleading statements remains open.
7. **A rejected 129-character password already follows the message.** R1 F2 and S1 F7 saw the minimum-only message at registration. P F9 also traces reset handling in `schemas/fields.py:47–50`. D-20a explicitly includes both limits. Decision explains the disagreement with S1's medium rating and the higher placement.
8. **Unmasked address text survives logging.** R16 F1 observed both servers retaining an invented address on a 404. P F10 traces the web formatter in `web/lib/log.ts:9–28`. BUG-195 covers web logging. D-20g, FastAPI rule 23 and Next.js rule 25 apply. Risk — real addresses supplied in logged text could persist in operational logs. No third-party access was demonstrated.
9. **Operators lose promised request attribution.** R16 F2 saw user 5 on the API line and no corresponding ID on the web line. P F10, BUG-195 and `web/instrumentation.ts:14–21` show the missing field. The logging task itself is incomplete. Decision applies.
10. **One intended invitation granted two admissions.** B F1 dropped the successful response, retried and demonstrated two emails, two valid links and two completed registrations. BUG-31 records the related post-commit queue failure. Risk — an extra account gains access to the invite-only service. Data applies even at occasional chance.
11. **The initial provider binding accepts live mode.** P F1 traces `payments/account.py:31–82` and `checkout.py:61–90`. Later account-mode protection does not reject the first live-mode association. Risk — a user promised test mode may incur an actual charge. Data and Chance preserve critical at rare chance.
12. **A live status change leaves the original controls in place.** P F6 and R1 F5 saw a newly Live lot without a bidding form. BUG-168 shows the reciprocal cancellation case. `lot-dialog.tsx:114` passes the initial lot to `BidPanel`. Reload was tried for opening and read for cancellation. Flow.
13. **The CI check gives false approval.** R28 F1 demonstrated a previously unrestricted string becoming an enum, a passing comparison and a 422 for an old value. P F19 and BUG-202 trace `bin/api-compat:148–186`. The demonstrated check failure invokes CI despite the earlier medium/test assessment. No incompatible deployed client was demonstrated.
14. **The release command can incorrectly report Healthy.** R16 F4 observed 204 and 302 returning success, with 503 correctly failing. P F12 and BUG-196 trace `bin/live-check:9–15`. Checking each status directly worked. CI applies. The reports disagree on chance and When.
15. **The displayed obligation is wrong after settlement.** B F6 saw Pay after payment and expiry. R4 F3 confirmed the paid example. BUG-171 and `my-bids.tsx:157–162` show the decision uses the order ID alone. Opening the order gives the true status. No second or late payment occurred. The final break tester calls this broken, while the other tester calls it working.
16. **A production restore can leave mixed-key auctions stranded.** BUG-382 traces restored and subsequent bids through `bidding.py:145` and `reveals.py:23–27`. The proof checks unrevealed entries before resuming, while `docs/deploy.md:210–223` does not. Risk — accepted bids under different keys cannot all be revealed by either key alone. The founder explicitly requested final review. The probability was estimated in the file, without a count.
17. **The app accepts a value the founder required it to reject.** R1 F3 saved `x` and confirmed it was public. PRD lines 896 and 501–502 specify city and state. Listing validation checks presence and length. Decision and Prevention apply despite the tester's working-flow assessment.
18. **The shared counter can grant another allowance while recent links remain within an hour.** BUG-28 and `accounts/rate_limits.py:26–46` establish the boundary behavior. The confirmation and reset handlers use five-link windows. PRD lines 72–76 and 90–94 retained those limits. Decision and Prevention apply to the hourly maximum. Bids have separate protection.
19. **The same malformed address passes two checks.** BUG-30 traces the pattern in `schemas/fields.py:32–36` and full-string comparisons in invitations and signup. The account may permanently retain the malformed address. Prevention and Flow apply independently of external mail delivery.
20. **The admin cannot reliably identify the subject of an action.** BUG-49, `accounts/names.py:8–16`, `admin/log_view.py:52–86` and STR-9 show that the literal name “Deleted user” is permitted and rendered identically to an erased account. Flow applies.
21. **A checked or removed upload can be replaced without another check.** BUG-55, `storage.py:69–82` and `listings/photos.py:186–236` establish the ten-minute address and the unchecked-row selection. STR-10 requires checking and deletion of invalid files. Risk — unvalidated files can persist in private storage. Prevention applies. No changed public copy or specific charge was shown.
22. **A scheduled edit is never delivered to existing viewers.** BUG-128 was partly fixed for opening. `scheduling.py:46–53` still saves changed scheduled terms without notification, and `withLive` omits start time. Reload is undiscoverable. Stale applies.
23. **The seller's authorization expires before the public update.** BUG-129 traces authorization at upload initiation, followed by `photos.py:153–165,211–236` without another auction check. Risk — a seller can alter what a bidder has already committed to buy. The public listing changes after the seller has lost permission. Data and Prevention apply.
24. **The missing image area cannot be reached by panning.** BUG-146 and `lot-photos.module.css:10–18` force the enlarged image into a cropped 4:3 box. The original proportions survive resizing. Panning moves that box. Flow applies. The ordinary gallery navigation checked by R11 does not settle this case.
25. **The rating is permanently attributed to the wrong account.** BUG-254 traces `deletion.py:162–170`, `ratings.py:18–40` and the deleted profile refusal. STR-47 promises public display. Risk — the buyer consumes the only rating submission without rating the intended seller. Data applies.
26. **The prepared report itself contains protected bid information.** R16 F3 decoded the $1,000,000 maximum from a live refusal draft. BUG-213 and `report-refusal.tsx:22–28` establish the path. BUG-207 is the related coverage gap. Risk — sending the unchanged draft gives support a maximum before closing. No email was sent in QA. Data and the explicit D-23 privacy decision apply despite the second-window trigger.
27. **An ordinary navigation sequence can leave no working Close or Escape.** BUG-91 recorded the failure at 1280 and 390. `use-close.ts:17–24` still treats forward history as evidence of a previous page. Entering the home address is the documented escape. Flow.
28. **The production safeguard is an explicit outstanding decision.** P F20 and BUG-77 distinguish account limits from the promised address limit. `docs/deploy.md:106` describes another timing check. PRD line 86 says “with the limit and the timing check due before the first release.” Decision applies to the outstanding work. Actual queue-opening latency remains unknown.
29. **The notice intercepts taps on the profile control.** BUG-141's 390-pixel Settings evidence and `outbid-notice.module.css:2–34` agree. Closing the notice restores access. Flow applies. The guide says a broken flow is “never `visual` or `test`.”
30. **Authentication discards the requested destination.** BUG-177 and BUG-37 trace the order and settings routes to `/sign-in`, followed by `/` in `sign-in-form.tsx:31–37`. Reopening the email link or selecting Settings works. Stale and Flow apply to opening the wrong screen.
31. **A bidder loses the comparison needed when raising.** BUG-187 and `bid-form.tsx:76,182–190` show the maximum only for leaders. Approved `b-outbid` explicitly shows the existing maximum. My bids supplies it. Flow applies to this missing bidding information.
32. **The response checker loses both order alternatives.** BUG-201 and `bin/api-compat:138–186` show multi-shape schemas reduced to an empty comparison. The reviewer found removing buyer fields and changing a seller price type passed. CI applies independently of item 13's request restrictions.
33. **The special upgrade sequence changes from a root command to bare migration commands.** BUG-203 and `docs/deploy.md:238–250` establish the omission. The configuration lives under `api/`. Running there is the documented workaround elsewhere. CI applies to the release failure path.
34. **Clear fails when the URL is already clear.** BUG-230 and `catalog-controls.tsx:41–62,91–95` show that resetting displayed values depends on a changed address. QA retained invalid 3000/2600 values and the error. Reload works. Flow.
35. **Two keyboard handlers consume the same dismissal.** BUG-298 traces `site-menu.tsx:36–42` and `catalog-controls.tsx:97–114`. The menu restores focus before the document listener moves it again. Toggling the menu with its own button avoids the conflict. Flow.
36. **The shortcut moves focus outside local Escape handlers.** BUG-314 traces `search-box.tsx:47–64`, the menu and the bell. Close the panel before invoking search. Filters retains its document-level Escape handling, so that part of the old claim is excluded. Flow.
37. **A bidder misses the promised in-place outcome.** BUG-324 and STR-63's close row show that refreshing the live-first paginated list can displace a newly closed auction. The bell supplies the outcome. Flow.
38. **The receipt's failure presentation does not identify the affected check and entry.** BUG-339 and `receipt-found.tsx:55–126` show a whole-file disagreement alongside successful individual checks and an unmarked log. Verify result supplies the marks. Flow applies to the demonstrated omission, without assuming a wrong winner.
39. **Escape depends on the browser focusing the opener.** BUG-349 and `notice-bell.tsx:75–101` retain a local key listener without moving focus on click. Clicking the bell again closes it. Flow. The claimed browser-specific behavior was read, not independently exercised in this audit.
40. **The email opens the wrong stage of verification.** BUG-162 and `notify/messages/lost.py:30–32` link to the closed lot. The approved email links to the result. Selecting Verify result on the lot works. Stale and Flow.
41. **The implemented check knowingly accepts a forbidden route-tree file.** BUG-6, P promise 157 and `bin/rules.py:101–104` show the CSS exception while Next.js rule 1 and its required check exclude it. This is an actual gate discrepancy. CI applies to the check, with no established customer failure.
42. **Other work cannot be saved while an invalid start survives the retry.** BUG-63 traces the date range in `listings/rules.py:33` and the single fallback save in `listing-drafts.ts`. Finishing the year allows another save. Flow. The precise partial-input sequence was traced in code.
43. **The privacy tests collide with legitimate timestamps on fixed dates.** BUG-100 and BUG-359 search whole responses for monetary digit strings at `test_public_log.py:239–242,411–416`. Epoch milliseconds beginning `20000` guarantee matching data during the specified 2033 interval. CI explicitly covers fixed dates. No maximum disclosure is established.
44. **The same setup has failed two CI runs.** BUG-266 records STR-50's 30.3-second timeout. The reviewer cites STR-80's 31-second timeout on the same setup. `report-refusal.spec.ts:51–62,125–139` retains the repeated contexts and sign-ins. CI explicitly covers repeated chance failures.
45. **The measured task finishes using a method the founder expressly rejected.** P F11 and BUG-107 trace direct auction inserts in `seed/load_test.py:98–124`. PRD lines 174–178 say “No exception”. Decision applies, while no production auction alteration was shown.
46. **The separate verifier disagrees with the approved presentation.** P F22 and R8 F2 confirm that the browser filters to two checks while `tools/verifier/verify.mjs:70–73` prints five. BUG-252. The result remains correct. Decision applies under PRD lines 296–300 and 930.
47. **The result is missing an approved section.** R8 F1 and S1 F2 show nine rows missing for lot 1254. BUG-194. The separate log exposes all nine maximums and matches. Both final testers recorded a working flow. Visual point 4 supports the final rating.
48. **The confirmation hierarchy is visibly wrong.** S93's row 100 and BUG-331 show 14px/600 versus 32px/700. The admin successfully removed the rating. Visual point 4 expressly includes a title at caption size.
49. **The banner cuts off the objects people are viewing.** S1 F1 and S24 C show roughly 43% of the scaled height at 1280, cutting wheels, watch edges and chair legs. Full photos remain available on the lots. Visual point 3.
50. **The approved field error appears only after other errors are resolved.** S1 F8, BUG-34 and screen 18 comparisons show the omitted taken-name message. A second submission reveals it. Visual point 4.
51. **The page exceeds both tested widths.** R1 F6 measured 1992 pixels at 390 and 2061 at 1280 for a valid 254-character address. Send again remains reachable. Visual point 2.
52. **Two controls occupy the same space while scrolling.** S70 F1 measured overlapping centers at 390×844 on screens 75 and 85. Scrolling back restored Zoom in both cases. Visual point 1. The guide expressly excludes a scrolling remedy from broken-flow treatment when the task still succeeds.
53. **The production privacy gate remains open by explicit instruction.** BUG-76 records inconclusive historical timing evidence, subsequent mitigations and the requirement for a real-host pass after BUG-284. Risk — reset activity might reveal account existence through timing. No current leak was demonstrated. The local checks cannot clear this hold.
54. **The auction may be lost permanently despite an occasional race.** BUG-259 traces `admin/accounts.py:57–70`, `opening.py:22–38` and `cancelling.py:26–46`. A scheduled auction can become Live before cancellation, and restoration does not reopen it. Risk — an auction and any accepted commitments can be terminated incorrectly. Data applies to the irreversible cancellation.
55. **An acknowledged release-order conflict remains.** BUG-277, P promise 191, the completion guide and `docs/deploy.md:117–122` describe different starting checkouts. A migration affecting backup records can stop release. The deployed-checkout procedure worked in prior QA. Allan explicitly approved low priority and later confirmed low severity. It remains a pre-release decision.
56. **Routine requests produce misleading operational noise.** BUG-14 records five successful calls and five error-level warning lines. This hinders diagnosis. No memory growth or alert delivery was proved.
57. **Permanent delivery refusals consume the error allowance repeatedly.** BUG-17 traces the retry and sweep paths. Its account-confirmation example creates recurring events even after the original delivery has become useless. The documented monthly event counts are estimates.
58. **Keyboard readers encounter an outline across the price line.** BUG-84 records both widths. The current listing link retains its enlarged hit area and negative margins. The task remains available. The mockup has the same defect.
59. **Keyboard and screen-reader users lose their place.** BUG-142 records focus returning to the document body. `outbid-notice.tsx:89–96` dismisses the notice without restoring focus.
60. **Keyboard users cannot see where zoom focus is.** BUG-145 traces focus on the enlarged view and clipping in `photo-zoom.module.css:16–23`. Arrow controls still work. REQ-14 AC7 requires visible focus.
61. **Screen-reader navigation cannot distinguish two pagers by name.** BUG-334 and `pager.tsx:15` give both admin profile navigation landmarks the name Pages. Both lists remain operable.
62. **The deployment example does not ensure processor isolation.** BUG-283 and `docs/deploy.md:15` show a CPU cap offered as isolation. Risk — reset-email work may share processing time with API requests and weaken the privacy mitigation. The host measurement is still outstanding.
63. **An operator may mishandle the most privileged connection string.** BUG-285 and `docs/deploy.md:106` say no application secrets are needed while requiring the database owner's URL from another computer. Risk — persistent credential copies or unnecessary database access can expose production data. No actual compromise was shown.
64. **A damaged upload can tie up the checking process.** BUG-52 identifies decoder exceptions outside the handled set in `listings/photos.py:277–298`. Its row remains pending and is selected again. Removal is available. The exact corrupt-file behavior was read, not reproduced.
65. **An incomplete read can destroy the uploaded copy.** BUG-53 traces `storage.py:80–91` and `photos.py`'s invalid-file deletion. Risk — the stored upload is lost and the seller must supply it again. Whether a particular storage failure returns short data without an exception remains unverified.
66. **Typed work disappears before autosave.** BUG-62 and `listing-form.tsx:75–84` show a 500ms timer. A hard reload before it runs loses the pending text. The seller must retype it.
67. **The previous bidder's private values can remain displayed.** BUG-157 and `bid-panel.tsx:26–33` show the initial standing restored when live information disappears. Risk — another person at the same browser can read retained details. No newly authorized server request was shown.
68. **Deletion can leave an incorrect saved record.** BUG-246 records notification 347 and traces the no-bid close through `deletion.py:69–88` and `closing.py:54–65`. Risk — a notification again references the erased account. No email or disclosure of a bidder identity was demonstrated.
69. **The recorded search vanishes during startup.** BUG-260's QA reproduced the lost query repeatedly with delayed scripts. `search-box.tsx` submits React state even when the displayed field has an earlier value. The user must re-enter the search.
70. **A buyer can write a review that cannot be accepted.** B F7 and BUG-264 show the removed rating omitted from the order's rated state, then rejected with 409. No duplicate is stored. The buyer's wasted submission is demonstrated independently of the unresolved wording question.
71. **The former user's private screen persists after an account switch.** B F8 saw the admin log, My bids and order content remain visible after the live identity changed. Risk — the replacement user sees information already rendered for the former account. Reload correctly enforces the replacement account's access and cannot undo what was seen.
72. **The team can miss repeated incidents.** BUG-23 and `docs/deploy.md:66,195–200` show a new-issue-only alert alongside recurring fixed messages. The uptime checker provides separate worker coverage. The founder specifically retained this for pre-release review.

## Open bugs and raises

Open bug files read: 265

All open BUG files in the trusted story snapshot were read. There were no B-prefixed files. The reviewer's 42 raises, 13 conditional raises and 18 can't-happen claims are below. Today's rating means the filed rating. A final report's differing rating remains in the numbered list. The reviewer cites an earlier commit, so the reasons distinguish surviving behavior from subsequently corrected behavior. BUG-226 and BUG-264 have empty reviewer reason sections.

### Raises

BUG-28 | low | critical | holds | The retained five-link limits can be exceeded across the counter boundary. Decision and Prevention.
BUG-30 | low | critical | holds | Both forms store or compare the malformed address, and changing an email is unavailable. Flow.
BUG-49 | low | critical | holds | The log cannot distinguish a live account from an erased target. Flow.
BUG-55 | low | critical | holds | A repeated upload can escape checking and deletion. Prevention.
BUG-128 | medium | critical | holds | Scheduled edits still leave viewers silently stale. Opening notification was fixed. Stale.
BUG-129 | medium | critical | holds | Photo publication can occur after edit permission ends. Data.
BUG-146 | medium | critical | holds | Cropping removes image areas from every bidder-accessible enlarged view. Flow.
BUG-192 | low | critical | holds | A final-minute watch misses the promised alert. A first bid can extend the auction. Decision.
BUG-213 | low | critical | holds | QA decoded the private accepted maximum in the prepared support report. Data.
BUG-223 | medium | critical | holds | Admin removal uses a stale bidder count without warning. Stale.
BUG-254 | low | critical | holds | The one permitted rating is saved to the shared deleted account and cannot be redone. Data.
BUG-259 | low | critical | holds | Suspension can irreversibly cancel a Live auction. The protected harm survives occasional chance. Data.
BUG-77 | low | high | holds | The address limit and timing prerequisite were expressly required before release. Decision.
BUG-100 | low | high | holds | Whole-response digit matching guarantees a false failure during fixed timestamp windows. CI.
BUG-107 | medium | high | holds | The founder refused an exception for exactly this loader. Decision.
BUG-141 | medium | high | holds | The profile button cannot be selected until the notice is dismissed. Flow.
BUG-143 | medium | high | holds | The old leader form offers a refused default. View lot refreshes it. Combined with BUG-152.
BUG-152 | medium | high | holds | The identical initial-lot dependency leaves an invalid minimum. Refusal supplies the corrected range.
BUG-168 | low | high | holds | Cancellation leaves actionable bidding controls. Reload restores the proper panel. Flow.
BUG-177 | low | high | holds | Sign-in lands on Browse. Reopening the email reaches the order. Stale.
BUG-187 | medium | high | holds | The approved outbid view includes the bidder's maximum. My bids provides the missing amount.
BUG-189 | low | high | holds | The exact approved warning independently establishes a decision violation. Final testers recorded critical.
BUG-190 | medium | high | holds but as critical | The approved increment fails to update silently. “It is critical when breaking it also breaks a flow or harms someone, even with a simple way around.”
BUG-194 | medium | high | holds | The entire revealed-bid section is missing. Final paired screenshots establish visual point 4. The log works.
BUG-201 | medium | high | holds | The order-response alternatives disappear from the required comparison. CI.
BUG-202 | medium | high | holds | The required check accepts narrowed inputs, independently demonstrated by R28 F1. CI.
BUG-203 | low | high | holds | The special deployment steps omit the required directory transition. A failed migration invocation is avoidable. CI.
BUG-230 | low | high | holds | Clear retains the invalid fields when navigation leaves the URL unchanged. Reload works.
BUG-252 | low | high | holds | The standalone tool violates the founder's two-check decision. Both verification outcomes are correct.
BUG-266 | low | high | holds | Two CI timeouts occurred in the same setup, including the discontinued grouping trial. CI.
BUG-277 | low | high | doesn't hold | The release risk persists, but Allan expressly approved low twice and `severity.deploy=low-critical` permits it. The guide says category overrides “replace a category's limits”.
BUG-298 | low | high | holds | The second Escape listener closes Filters and steals the required return focus. Button dismissal works.
BUG-314 | low | high | holds | Search moves focus outside the menu or bell's Escape handler. Filters still handles Escape globally.
BUG-324 | medium | high | holds | The bidder loses the in-place final result on a full page. The bell supplies it.
BUG-331 | medium | high | holds | Final screenshots establish a title at caption size. “1 to 4 are at least high.”
BUG-332 | low | high | doesn't hold | Caption and border colors retain the information. “5 to 7 are medium.” S1 F5 records medium for the caption.
BUG-333 | low | high | doesn't hold | Inline countdowns preserve all information. “5 to 7 are medium.” S1 F10 and S70 F6 retain differing ratings.
BUG-338 | low | high | doesn't hold | The 3px title difference falls under point 7. “5 to 7 are medium.” S1 F4 records medium.
BUG-339 | low | high | holds | The failed file lacks required failure marks in the receipt path. Verify result supplies them.
BUG-349 | low | high | holds | A local Escape handler cannot receive the key when browser focus stays outside the bell. Clicking again works.
BUG-359 | low | high | holds | Its whole-response check has the same guaranteed timestamp failure as BUG-100. CI.
BUG-369 | medium | high | doesn't hold | The scrolled state has no approved comparison, preserves controls and narrows rows for clearance. Even point 5 is medium.

### Depends on Allan

**False statements that still allow completion**

BUG-32 | low | critical | depends on Allan | The rolling 24-hour allowance can make “tomorrow” untrue before the actual retry time.
BUG-43 | low | critical | depends on Allan | An expired-link screen promises mail even when the quota prevented it.
BUG-51 | low | critical | depends on Allan | A URL alone can display confirmation although actual bidding permissions remain protected.
BUG-130 | low | high | depends on Allan | Edit remains visible after the first bid, but unauthorized changes are refused.
BUG-137 | medium | critical | depends on Allan | Review counts down to an obsolete end although a valid bid can finish. The shared stale-review cause is already item 1.
BUG-150 | medium | high | depends on Allan | The old winning indication can briefly return before refresh. The actual result is correct.
BUG-171 | low | high | depends on Allan | Pay is misleading after settlement. The correct order still opens. B F6 independently places this on the main list.
BUG-188 | low | critical | depends on Allan | The stated minimum exceeds the accepted one. P F8 independently identifies a broken decision path.
BUG-226 | low | critical | depends on Allan | The file shows three different failures labeled “After the end”. The reviewer supplied no further proof.
BUG-264 | low | critical | depends on Allan | The duplicate rating remains blocked. B F7 establishes wasted work, but its chance was occasional and the reviewer supplied no separate reason.

**An auction that never closes**

BUG-11 | medium | critical | depends on Allan | A database interruption can stop the worker successfully. The deployment guide now requires restart after every exit. An indefinitely stopped worker also requires failed operational recovery.

**Extreme values**

BUG-106 | low | high | depends on Allan | A leader near $1 million receives an impossible suggestion. Entering the permitted cap works.
BUG-345 | low | critical | depends on Allan | Unpaged requests failed for one seller with about 100,000 listings. Normal use of that concentration is unestablished.

### Can't happen

BUG-2 | low | can't happen | holds: already fixed | REQ-10 AC9 and the browser now provide the Unsold result and its checks.
BUG-3 | low | can't happen | holds: mockup only | The built email and payment pages retain their surrounding information and navigation.
BUG-4 | low | can't happen | holds: already fixed | The built dialog positioning, receipt label, log order and form spacing have dedicated corrections. The separate scrolling overlap is item 52.
BUG-21 | low | can't happen | holds: guardrail | Production selects have short fixed choices or no error state.
BUG-29 | low | can't happen | holds: guardrail | The API and form stop both over-limit cases before offering the range. BUG-106 concerns a different suggestion.
BUG-58 | low | can't happen | holds: guardrail | Application auction writers update the row before logging, bypassing the savepoint branch.
BUG-65 | low | can't happen | holds: already fixed | Real lot queries replaced the stub and a separate search test covers draft exclusion.
BUG-93 | low | can't happen | holds: guardrail | Publishing requires ready photos and removal cannot leave a published lot without one.
BUG-108 | low | can't happen | holds: guardrail | The catalog limits the outgoing search to 200 characters.
BUG-117 | low | can't happen | holds: already fixed | The locked start field reads the saved listing's terms.
BUG-163 | low | can't happen | holds: already fixed | My bids retains its most recent live standing while the closing refresh completes.
BUG-179 | low | can't happen | holds: already fixed | My listings expressly hides scheduled bid counts.
BUG-237 | low | can't happen | holds: already fixed | Both result paths now use the full no-winner-or-price sentence.
BUG-248 | low | can't happen | holds: guardrail | Reciprocal sample rows still exist locally, but production loading, buyer-only writes and seller-only profile queries prevent the reported customer effect.
BUG-279 | low | can't happen | holds: already fixed | The README and deployment guide now describe a backup for every changed release.
BUG-354 | low | can't happen | holds: guardrail | Notification subjects retain their published auction, listing title and number.
BUG-364 | low | can't happen | holds: guardrail | The live model remains separate from the HTTP schema.
BUG-371 | low | can't happen | holds: already fixed | The nested Close now uses its own dialog's position, allowing the phone sweep to check clipping.

### Added

These entries had no reviewer proposal. Their filed or reported ratings remain unchanged. Items already combined with a critical or high final finding retain that stronger finding's placement.

BUG-6 | medium | added | holds | The actual rules gate accepts an expressly prohibited route-tree stylesheet. Item 41.
BUG-14 | low | added | holds | Routine successful calls produced error-level messages. Item 56.
BUG-17 | medium | added | holds | Permanently refused deliveries repeatedly consume monitoring capacity. Item 57.
BUG-23 | medium | added | holds | New-issue-only alerting suppresses repeat incident emails. Item 72.
BUG-31 | low | added | holds | A committed invitation followed by a failed response can produce another grant. B F1 demonstrated the consequence. Item 10.
BUG-34 | low | added | holds | The approved registration message is absent alongside other errors. S1 F8 supplies the paired comparison. Item 50.
BUG-37 | low | added | holds | Sign-in loses Settings just as it loses the order destination. Item 30.
BUG-52 | medium | added | holds | A malformed upload can leave an unchecked row in a repeating worker cycle. Item 64.
BUG-53 | medium | added | holds | The short-read path can delete the uploaded copy. Item 65.
BUG-62 | low | added | holds | A refresh inside the save delay loses unsaved words. Item 66.
BUG-63 | low | added | holds | Invalid start data can defeat both attempts to save other draft changes. Item 42.
BUG-84 | medium | added | holds | The focus outline obscures price information for keyboard users. Item 58.
BUG-91 | medium | added | holds | Back navigation reproduced an inescapable lot dialog using its normal controls. Item 27.
BUG-142 | low | added | holds | Notice dismissal resets keyboard navigation to the document body. Item 59.
BUG-145 | medium | added | holds | Zoom clipping hides the focused region's indicator. Item 60.
BUG-157 | medium | added | holds | The old bidder's standing and maximum remain visible after sign-out. Item 67.
BUG-162 | low | added | holds | Verify result lands on the closed lot instead of the promised destination. Item 40.
BUG-174 | low | added | holds | B F4 confirms the disconnected review still calls an old amount current. Item 1.
BUG-195 | low | added | holds | R16 F1–F2 demonstrate both the redaction and attribution faults. Items 8–9.
BUG-196 | low | added | holds | R16 F4 demonstrated false success for two unsupported health statuses. Item 14.
BUG-246 | low | added | holds | QA confirmed that a notice reappeared against an erased account. Item 68.
BUG-260 | medium | added | holds | QA repeatedly lost a search typed before hydration. Item 69.
BUG-283 | low | added | holds | The documented resource limit does not ensure the required processor separation. Item 62.
BUG-285 | low | added | holds | The launch check requires a database-owner credential despite its assurance about secrets. Item 63.
BUG-334 | low | added | holds | Screen-reader users cannot distinguish the profile's two navigation landmarks by name. Item 61.
R1 F3 | medium | added | holds | A public listing with `x` as its location was demonstrated despite D-20. Item 17.
B F8 | medium | added | holds | The former account's rendered private information remained readable after the switch. Item 71.

### Test gaps

BUG-140 and BUG-207 accompany demonstrated application faults in items 3 and 26. Neither needs a second product item.

P F21 combines BUG-375 and BUG-380. The proof programs can overlook incorrect refusals, but the reports establish no actual incorrect refusal in the measured runs. The gap remains separate from a demonstrated bidding failure. The same distinction applies to the other coverage-only stories.

The fixed-date and repeated CI failures in items 43–44 have direct check-failure evidence. They qualify under the CI rule independently of the behavior being tested.

### Question 4 ordering

The following is the order of the reviewer's supported raises and the additions. Combined IDs indicate one underlying problem. Proposed levels remain the reviewer's, except where the guide requires the explicitly stated different conclusion. Additions retain their source ratings.

**Critical, normal chance — broken flow or harm**

BUG-28, BUG-30, BUG-49, BUG-55, BUG-128, BUG-129, BUG-146, BUG-190, BUG-192, BUG-223, BUG-254.

**Critical, occasional or rare — protected data or irreversible harm**

BUG-259, BUG-213.

**High, normal chance — broken flow, deployment or required check**

BUG-141, BUG-143/152, BUG-168, BUG-177/37, BUG-187, BUG-201, BUG-202, BUG-203, BUG-230, BUG-298, BUG-314, BUG-324, BUG-339, BUG-349.

**High, fixed-date or repeated CI failure**

BUG-100/359, BUG-266.

**Added findings already represented by a critical or high final rating**

BUG-31, BUG-174, BUG-195, BUG-196. Their evidence is combined in the corresponding main-list items.

**Other added medium findings showing broken work, harm or a required check failure**

BUG-6, BUG-17, BUG-23, BUG-52, BUG-53, BUG-84, BUG-91, BUG-145, BUG-157, BUG-260, R1 F3 and B F8.

**Other added low findings showing broken work or harm**

BUG-14, BUG-62, BUG-63, BUG-142, BUG-162, BUG-246, BUG-283, BUG-285 and BUG-334. BUG-37 is counted with BUG-177 above.

**Other supported raises where the underlying task still finishes**

Six proposed high — BUG-77, BUG-107, BUG-189, BUG-194, BUG-252 and BUG-331. BUG-189 also has independent critical final findings.

One added low — BUG-34, already represented by a high final visual finding.

The 13 conditional raises remain separate. The five unsupported raises and 18 supported can't-happen conclusions do not enter the upgrade order. No bug file was changed or closed.

## Reports read

All filenames below are under `.pod/reports/`. All name the audited commit.

| Reference | Report | Verdict |
|---|---|---|
| P | product-final-review-20261230T215428Z.md | changes |
| S1 | screens-1-23-final-qa-20261230T220913Z.md | changes |
| S24 | screens-24-46-final-qa-20261230T221803Z.md | changes |
| S47 | screens-47-69-final-qa-20261230T222714Z.md | changes |
| S70 | screens-70-92-final-qa-20261230T223534Z.md | changes |
| S93 | screens-93-115-final-qa-20261230T224244Z.md | changes |
| R1 | requirements-1-3-final-qa-20261230T225036Z.md | changes |
| R4 | requirements-4-7-final-qa-20261230T230155Z.md | changes |
| R8 | requirements-8-10-final-qa-20261230T231335Z.md | changes |
| R11 | requirements-11-15-final-qa-20261230T232400Z.md | blocked |
| R16 | requirements-16-18-final-qa-20261230T233215Z.md | changes |
| R19 | requirements-19-23-final-qa-20261230T235108Z.md | pass |
| R24 | requirements-24-27-final-qa-20261231T000807Z.md | pass |
| R28 | requirements-28-32-final-qa-20261231T001735Z.md | changes |
| B | break-1-final-qa-20261231T002459Z.md | changes |

The 105 final findings comprise 36 critical or high and 69 medium or low. Nine medium or low final findings are represented in the main list, including those combined with stronger findings. The following count concerns final-report findings, separately from the open-bug trial inventory.

This audit used the trusted PRD, mockup, guides, stack rules and story snapshot, the supplied reports and selected implementation files. No browser, server, installation or test was started. No repository file was edited.

60 medium and low findings are not listed; 58 of them hold the release until they are fixed or the founder lets them through: 0 marked `now`, 58 `release` and 0 data or security marked `later`.

The founder confirms this list before anything is fixed: add, remove, move or reorder.
