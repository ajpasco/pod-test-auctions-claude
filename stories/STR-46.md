# STR-46: Public profile
Requirements: REQ-15, REQ-8, REQ-9
Visible: yes
Product: yes
Files: api/app/routers/profiles.py, api/app/accounts/profiles.py, api/app/seed/ratings.py, api/tests/accounts/test_profiles.py, web/app/(public)/profiles/**, web/components/profile/**, web/components/lot-dialog/**, web/lib/features/profile.ts, web/lib/api/profiles.ts, web/e2e/profile.spec.ts
## What
- Anyone opens a user's [profile](../docs/mockup.html#v-profile) from "Sold by" on a lot. A user opens their own from the profile menu.
- It shows the display name, average rating, number of ratings, the latest 20 comments and their listings. Only an admin also sees the number of orders left unpaid; the founder changed this on 2026-12-21 (BUG-112).
- Each comment shows its stars and month, but not its writer or the lot. The founder changed this on 2026-12-20 (BUG-110).
- With no ratings, it says "No ratings yet."
## Out of scope
Giving a rating (STR-47) and removing one (STR-50). Sample data supplies ratings here.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Visitor opens the sample seller's profile | works | Average, counts, comments and listings |
| New account | edge | "No ratings yet."; an admin sees 0 unpaid orders |
| 25 ratings, 22 of them with comments | edge | The average of all 25, and the latest 20 comments |
| One order Unpaid and one awaiting payment | edge | An admin sees 1; a visitor, a member and the account itself see no count, on the page or in the API's answer |
| A removed rating | edge | Not shown, not counted, not in the average |
| Drafts and bids of this user | edge | Neither is shown, on the page or in the API's answer |
| Read the API's answer | edge | No email |
| Unknown or deleted account | fails properly | Not found |
## Notes
Needs STR-16.
