# STR-87: Release checks and logs: narrowed requests fail the compatibility check, only 200 is healthy, and logs carry the user ID and "[email]"
Requirements: REQ-31, REQ-16
Visible: no
Product: no
Files: bin/api-compat, bin/live-check, api/app/observability.py, web/lib/log.ts, web/instrumentation.ts, web/proxy.ts, web/lib/api/session.ts, api/tests/test_api_compat_requests.py, api/tests/test_live_check_status.py, api/tests/test_log_email_mask.py, web/tests/log-identity.test.ts
## What
- BUG-202 (audit item 13): `bin/api-compat` fails when a request stops accepting what it took (REQ-31 AC1, "accepts every value it accepted"; AC3): a property removed from a request object that sets `additionalProperties: false`, a free-text request field or query value that gains an `enum` or `const` (as R28 F1's `show` query did, from a string to a list), and a request value with no type that gains one. Each is named in the failure, and a line in `api/compat-exceptions.txt` still lets a deliberate break through.
- BUG-196 (audit item 14): `bin/live-check` counts each `/healthz` as healthy only when it answers exactly 200 (REQ-16 AC9, "it counts as healthy only when it answers exactly 200"); 204, 302 and any other answer fail, naming the address.
- BUG-387 (item 8): every line both servers log replaces text shaped like an email address with "[email]" (REQ-16 AC9, D-20g): the API's request line for `/qa16@example.com` logs `"path": "/[email]"`, and the web server's "Delivery to qa16@example.com failed" logs "Delivery to [email] failed". The query is still removed from addresses, as now.
- BUG-195 (item 9): the web server's lines for a signed-in request carry that user's ID, as the API's do (REQ-16 AC9, "the server and the front end's server both log the signed-in user's ID"; `docs/spec.md`, "Errors, logging and monitoring"). A signed-out request's lines carry none.
## Out of scope
What either server logs beyond the user ID and masking. `api/compat-exceptions.txt`: no `release-*` tag exists yet, so nothing is compared until the first release. The other release scripts (`bin/deployed-commit`, `bin/verify-all`).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-31 AC3: a request object with `additionalProperties: false` loses a property | fails properly | `bin/api-compat` fails and names the endpoint and property (BUG-202) |
| REQ-31 AC3: a free-text query value, such as `show`, gains an `enum` | fails properly | Fails and names it |
| REQ-31 AC3: a request field gains a `const` | fails properly | Fails and names it |
| REQ-31 AC3: a request value with no type gains one | fails properly | Fails and names it |
| REQ-31 AC1: a request object without `additionalProperties: false` loses a property, or an `enum` gains a value | works | Passes |
| REQ-31 AC3: one of those breaks with its line in `api/compat-exceptions.txt` | edge | Passes, as other excepted breaks do |
| REQ-16 AC9: every `/healthz` answers 200 | works | `bin/live-check` exits 0, as now |
| REQ-16 AC9: one `/healthz` answers 204, and another time 302 | fails properly | Exits non-zero and names that address (BUG-196) |
| REQ-16 AC9: one answers 503 | fails properly | Exits non-zero and names it, as now |
| REQ-16 AC9: GET `/qa16@example.com` on the API | works | Its request line's path is `/[email]` and no line holds the address (BUG-387) |
| REQ-16 AC9: the web server logs "Delivery to qa16@example.com failed" | works | "Delivery to [email] failed" |
| REQ-16 AC9: an address with a query and an email in its path | edge | The query removed and the email replaced |
| REQ-16 AC9: Garage, signed in, opens lot 1308 | works | The web server's line carries Garage's user ID, the one the API logs (BUG-195) |
| REQ-16 AC9: a signed-out visitor opens lot 1308 | works | No user ID, and no error |
| REQ-16 AC9: an error in a page for a signed-in user | edge | The error line carries the request ID and user ID, with no query or cookie |
## Notes
Needs none.
Closes BUG-202, BUG-196, BUG-387 and BUG-195: each bug gets its own `Status: fixed` when this story merges (the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card)).
No locked test is expected to change. `api/tests/test_scripts.py` (STR-58, STR-35) holds the scripts' present tests, which must keep passing; the new cases go in the new files above, which may import its helpers.
BUG-195 names D-20g as a question; D-20g in `docs/prd.md` REQ-16 AC9 now settles it, and BUG-387 holds the masking for both servers.

BUG-406 is fixed in this story before it merges: asked "Should I tell opus-orchestrator to have Claude fix BUG-406 before merging STR-87?", the founder replied "yes" (2026-12-31 about 16:05 EST; Opus 5.6 for the founder, msg_2e96f8b2b8f3, under the backlog rule). Build round 3 does BUG-406's fix only: anchor the start of the email pattern so each run is tried once, `(?<![\w.%+-])[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}` or an equivalent, in `api/app/observability.py` and `web/lib/log.ts`, with a test for each server first, and give in the build report the time for one request whose path is 100,000 letters before and after. Also closes BUG-406 when this story merges. BUG-407 and BUG-408 stay on the backlog.
