# STR-64: A profile's listings follow live, 24 a page
Requirements: REQ-21, REQ-15, REQ-5
Visible: yes
Product: yes
Files: api/app/routers/profiles.py, api/app/accounts/profiles.py, api/app/schemas/profiles.py, api/tests/accounts/test_profiles.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/profiles.ts, web/components/profile/**, web/app/(public)/profiles/**, web/e2e/profile.spec.ts
## What
- On a [profile](../docs/mockup.html#v-profile), each listing's price, bid count, status and time left update within 1 second, for visitors and signed-in users.
- The listings show 24 a page, with next and previous pages.
- A profile's listings gain `ends_at`. For one release the endpoint without `page` still answers with every listing.
## Out of scope
Ratings, which stay as they are.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| A bid on one of the profile's live listings | works | Its price and bid count change within 1 second |
| A listing closes while the profile is open | edge | Its status changes to Sold or Unsold |
| 30 listings | works | 24 on the first page, 6 on the next |
| A live listing under a day from its end | works | Its time left ticks each second |
| The endpoint without `page` | edge | Every listing, as before |
| A visitor opens the profile | works | The same live updates |
| The connection drops | fails properly | Prices marked as last known, then caught up |
| Read the profile's answer | edge | No draft listing, and nothing the privacy table keeps from everyone |
## Notes
Needs STR-29, STR-31 and STR-46.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
