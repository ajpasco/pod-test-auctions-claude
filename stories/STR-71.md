# STR-71: Notices arrive at once
Requirements: REQ-23, REQ-5
Visible: yes
Product: yes
Files: api/app/notify/queue.py, api/app/notify/due.py, api/app/live/listener.py, api/app/live/hub.py, api/app/live/viewers.py, api/app/schemas/live.py, api/tests/live/test_notices_live.py, web/lib/live.ts, web/tests/live.test.ts, web/components/notice-bell/**, web/components/live-provider/**, web/e2e/notices-live.spec.ts
## What
- A bidder's outbid, won and lost notices light the [bell](../docs/mockup.html#b-notices)'s red dot within 1 second, on every page they have open, without reloading.
- Every place that writes a notice row tells the live connection when the row is committed. The signed-in user's pages then load the list again.
- The on-screen outbid notice of REQ-5 AC5 stays as it is.
## Out of scope
The bell's list and panel (STR-70).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Outbid while on another page | works | The red dot within 1 second, and the outbid notice as before |
| The bidder wins and loses at a close | works | The red dot within 1 second for each |
| A bid's transaction rolls back | edge | No sign is sent |
| The sweep writes an ending-soon row | works | The user's pages hear of it |
| Two API copies, the user connected to the other one | edge | The sign still arrives within 1 second |
| Read the message sent to the browser | edge | Only `{"notices": true}`, and the database message carries only the user's ID |
| Another user's pages and a visitor's page | fails properly | Nothing arrives |
| A confirmation email row | edge | The page loads the list again; the dot stays off |
| The connection drops and returns | edge | The list is loaded again on return |
## Notes
Needs STR-30 and STR-70.
Both places that insert a notification row, `queue.add` and the sweep in `notify.due`, issue `NOTIFY user_notices` in the same transaction (rule 22 of `rules/fastapi.md`).

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
