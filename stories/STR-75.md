# STR-75: Admin screens as drawn
Requirements: REQ-11, REQ-9, REQ-14
Visible: yes
Product: yes
Files: web/components/admin-accounts/**, web/components/remove-rating/**, web/components/reason-dialog/**, web/components/dialog/**, web/e2e/admin-drawn.spec.ts, web/e2e/admin-accounts.spec.ts
## What
- BUG-270: on [Accounts](../docs/mockup.html#a-accounts) at 390, each account's status tag and **Suspend** or **Restore** start at the left content edge, lined up with the avatar, on the line under the name. Every email is in the monospaced face.
- BUG-262: each avatar on Accounts is black with white initials, as a-accounts draws it.
- BUG-265: an admin's [view of a profile's ratings](../docs/mockup.html#a-rating) has no "Ratings" heading, so none is left after the last rating goes. The stars and **Remove** sit together, at the right from 741 and at the left at 390. The list keeps the accessible name "Ratings".
- BUG-222: the reason dialogs have no close (X) button, as [Remove a listing](../docs/mockup.html#a-remove), [Suspend](../docs/mockup.html#a-suspend), [Restore](../docs/mockup.html#a-restore) and [Remove a rating](../docs/mockup.html#a-rating-remove) draw them. Escape and **Keep listing**, **Close** or **Keep rating** still close them (REQ-14 AC5).
## Out of scope
The admin header's logo, bell and menu (STR-69, STR-70), and "Lotline admin" wrapping at 390 (BUG-197). Close buttons on other dialogs.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Accounts at 390 | works | Each tag and button start 16 pixels from the left, in line with the avatar, matching a-accounts |
| Accounts at 1280 | works | Tag and button at the row's right; emails in Geist Mono; matching a-accounts |
| Accounts, dark setting | edge | Avatars use the night token with white initials, from `styles/tokens.css` |
| "Maximiliana Featherstonehaugh" at 390 | edge | Nothing cut off; no sideways scrolling |
| A profile with two ratings, as an admin, at 1280 and 390 | works | No "Ratings" heading; stars and Remove together, matching a-rating |
| Remove the last rating | edge | "No ratings yet." and no heading |
| Each reason dialog, at 1280 and 390 | works | No close (X) button, matching its mockup screen |
| Escape in a reason dialog | fails properly | It closes and nothing is sent |
## Notes
Needs STR-2, STR-48, STR-49, STR-50, STR-73 and STR-74.
Closes BUG-270, BUG-262, BUG-265 and BUG-222: each bug gets its own `Status: fixed` when this story merges.
QA: for each bug, capture the app and the mockup at 1280 and 390 and cite both paths.
One locked test change is allowed (Opus 5.6 for the founder, msg_8202a9b08cab, under the founder's mockup rule of 2026-12-25): STR-49's typeface check at `web/e2e/admin-accounts.spec.ts:140-144` now expects the monospaced face, as a-accounts draws it. Its commit has a `Test-change: STR-49` trailer, a true Why line and a To pass as written line (AGENTS.md). No other locked line changes: `web/e2e/admin-accounts.spec.ts:193` takes the last "Close" button, and `web/e2e/admin-ratings.spec.ts:55` finds the list by its name. New tests go in `web/e2e/admin-drawn.spec.ts`.
It builds after STR-73, which adds the `--mono` token (BUG-95) the emails use, and after STR-74, which also changes `reason-dialog`. This story gives the shared dialog a way to leave out its close button; STR-78 reuses it.
Accounts rows have no thumbnail, so BUG-197's slip about badges under one does not apply.
For the founder: the earlier choice to keep BUG-222's close button was a stand-in's, not yours, so this story removes it as drawn. Say if you want it kept.

Round 3 (Opus 5.6 for the founder, msg_46ecceab7a5f), after round 1 review `pass` (.pod/reports/STR-75-review-20261226T074651Z.md): redo the locked test change the way STR-73 did, with no rewritten commits.
1. Let the round 1 QA finish first. If it finds something that blocks, fix it in this same round.
2. Put back 5baa4c7 exactly: `Test-change: STR-49 put back 5baa4c7` with `Restores: 5baa4c7`.
3. Make the typeface change again as one new commit. It changes the check at `web/e2e/admin-accounts.spec.ts:140-144` and the typeface sentence in the header comment at line 9, because that sentence describes the same check. Nothing else moves, the apostrophe included. The Why line names both places and is true. The trailer and the new comment both credit "Opus 5.6 for the founder, msg_8202a9b08cab, under the founder's mockup rule of 2026-12-25".
4. No app code changes in this round unless QA's findings need them. Then review rules on the new commit, and QA and all five hosted checks run on the exact head.
5. The stale comment at line 201 is BUG-290 and the dialog title's extra 8px at 390 is BUG-291, both low on the backlog; this story does not fix them.
If review or QA returns `changes`, or CI fails, stop and bring the options to the founder.
