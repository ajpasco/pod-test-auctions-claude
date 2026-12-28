# STR-80: The browser tests run in groups side by side on GitHub (a trial)
Requirements: none (test tooling)
Visible: no
Product: no
Files: checks/test, web/playwright.config.ts
## What
- On GitHub (`GITHUB_ACTIONS=true`), `checks/test`'s Playwright step runs the browser tests in three groups side by side, with Playwright's own `--shard=<n>/3`. Off GitHub it runs them as one group, as today, unless `PLAYWRIGHT_GROUPS` asks for more.
- Each group has its own database (`POD_DATABASE`) and its own ports (`POD_PORT`, ten apart: the app's three and the next seven the tests start, as `checks/env.sh` says), so no group can touch another's data or servers.
- The step fails if any group fails, and each group's output is labelled with its number.
- Every test that runs today still runs, once each: no test is removed, skipped, retried or changed. The migration round trip, pytest and Node's test runner are unchanged and still run first.
## Out of scope
`.github/workflows/` and every other kit file. Postgres settings. Any locked test: if one would have to change, the build stops and asks.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| `--list` before and after | works | The same test names, the same count (592 on 2fbd057), each in exactly one group |
| One group's test fails | fails properly | The step exits non-zero, and the log names the group and the test |
| Two groups at once | edge | Each uses its own database and ports; no test sees another group's rows |
| Off GitHub, no `PLAYWRIGHT_GROUPS` | edge | One group, as today |
| The whole GitHub test job, three runs on the same head | works | All three pass |
## Notes
Needs none.
Allan's yes, 2026-12-27 at 14:37 EST (relayed by Opus 5.6, msg_34c4b18161b0), to "Can the Claude team try running its browser tests in groups side by side, and keep it only if every test passes three times in a row?": "yes.. how many are there?". The change to `checks/` is a founder finding, and that yes answers it.
It is its own small pull request into the batch, and batch 16 does not wait for it. Its pull request shows the `--list` names and counts before and after.
It is kept only if the whole GitHub test job passes three times in a row on the same exact head. One failure of any kind ends the trial: the log is kept, nothing is rerun, and the browser tests go back to one group.
Today (#169's job on the batch): the test job took 75 min, of which Playwright took 62 min for 592 tests with 1 worker, and pytest 11 min. Each group starts its own API, stand-ins and web server, so keep each group's database pool small; Postgres settings stay as they are.
The groups are ten ports apart, not seven as this story first said: with seven, a group's test servers took the next group's app ports (.pod/reports/STR-80-review-20261227T210746Z.md, finding 3). The orchestrator wrote seven in error; ten keeps every group apart.

Trial result, 2026-12-28: ended on its first GitHub run, so it is not kept and the browser tests stay one group (Opus 5.6 for the founder, msg_3903e9fc8493: "If not, close it and batch 17 goes on without it"). Pull request #176's test job failed after 52m10s, where batch 16's one group took 1h26m58s on #175. Three tests near Playwright's 30 s limit timed out with the three groups sharing one runner: `report-refusal.spec.ts:125` and `:347`, and `lot.spec.ts:465`. Log: .pod/reports/STR-80-ci-20261228T144907Z.md. Nothing was rerun, and #176 is closed.
