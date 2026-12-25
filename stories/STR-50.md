# STR-50: Admin removes an abusive rating
Requirements: REQ-9, REQ-11
Visible: yes
Product: yes
Files: api/app/routers/admin_ratings.py, api/app/admin/ratings.py, api/app/accounts/profiles.py, api/app/schemas/profiles.py, api/app/schemas/admin_ratings.py, api/tests/admin/test_remove_rating.py, api/openapi.json, web/lib/api/generated/**, web/app/(public)/profiles/**, web/components/profile/**, web/components/remove-rating/**, web/lib/api/admin-ratings.ts, api/app/admin/actions.py, api/app/admin/errors.py, web/e2e/admin-ratings.spec.ts
## What
- On a [profile](../docs/mockup.html#a-rating), an admin sees each rating with its writer and **Remove** beside it. Nobody else sees either (D-24).
- [The dialog](../docs/mockup.html#a-rating-remove) needs a reason of up to 500 characters.
- The rating leaves the profile, its count and its average. The removal and reason go into the admin log.
## Out of scope
Editing a rating, and putting one back. Showing writers on public profiles.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Remove the 2-star of ratings 2 and 5 | works | The average becomes 5.0 with 1 rating, and one admin entry |
| An admin opens a profile | works | Each rating names its writer |
| A visitor, the rated person and another account open it | fails properly | No writer in the page or in the API's answer |
| A rating whose writer deleted their account | edge | It names no one, to the admin too (REQ-15 AC3) |
| Remove the only rating | edge | "No ratings yet." |
| No reason, and 501 characters | fails properly | The PRD's message, and the text stays |
| Remove twice | edge | One entry |
| The writer rates the same order again | fails properly | Refused: one rating for each order still holds |
| An ordinary account or the rated person calls the API | fails properly | Refused |
| A rating without a comment | edge | An admin can still find and remove it |
## Notes
Needs STR-47 and STR-48.
The public profile lists comments only, so an admin's view lists every rating.
Admins see who wrote a rating so they can judge one reported as abusive (REQ-9 AC2, D-24).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Open bugs to fix in this story (the founder's batch 13 answer, Opus 5.6, for the founder, msg_50034da6a6de: "BUG-248's profile count goes into STR-50. Its sample-data part stays filed."):
- BUG-248, profile count part: `api/app/accounts/profiles.py:68` counts every rating an account received. A profile counts only the ratings it received as a seller (founder, 2026-12-21; REQ-9 AC2, REQ-15 AC1). The sample-data part (`api/app/seed/ratings.py`, outside Files) stays open.

Other open bugs that name its files stay filed: BUG-24 and BUG-201 are about `bin/generate-client` and the compatibility check, BUG-93 about the bid count, and BUG-102's month and test gaps are in files outside Files (checked 2026-12-25).
