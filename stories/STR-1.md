# STR-1: Skeleton for every feature
Requirements: REQ-10, REQ-11, REQ-16
Visible: no
Product: no
Files: api/**, web/app/**, web/lib/**, web/tests/**, bin/**, README.md
## What
Lays down what features share, so later stories rarely edit the same file.
- Every remaining table in the spec's data model, in one reversible `app` revision, with its models, unique rules and indexes, and the trigger that refuses UPDATE and DELETE on `log_entries` and `admin_actions`.
- One router and one schemas module for each resource, with the full request and response models, already in `main.py`, `openapi.json` and the generated client. One `errors.py` for each area, with its handler registered.
- The real shared dependencies: admin check, confirmed-email check, suspension check, Origin and CSRF check, and the rate-limit counter.
- Every Procrastinate task declared in `tasks.py`, calling a function in its area. The minute sweep calls one `due.py` in each area, empty for now. The worker's 250 ms loop calls `opening` and `closing`, which do nothing yet.
- One sample-data file for each feature in `api/app/seed/`, empty, already in the load order.
- One route file for each page, and one menu entry for each feature in `web/lib/features/`, marked not ready.
- A stub endpoint keeps its access check, then refuses with "not available" and changes nothing. A stub page answers 404, and its menu entry stays hidden until its story marks it ready.
## Out of scope
Any working feature, any screen, and sample rows.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Migration round trip | works | Every table is made, dropped and made again |
| UPDATE or DELETE on `log_entries` and `admin_actions` in SQL | fails properly | The database refuses each |
| Insert a second row that breaks each unique rule in the data model | fails properly | The database refuses it |
| Call a helper route with a wrong Origin, or a missing or another session's CSRF token | fails properly | 403, nothing changed |
| Use each access dependency as a visitor, an unconfirmed, a suspended and an ordinary account | fails properly | Each is refused with its stable code |
| Two processes count against one rate limit at once | edge | No request over the limit passes |
| A feature marked not ready, using a test-only feature | edge | It is absent from the menu list |
| Run the sweep and the worker loop with nothing due | edge | No error and no row changed |
## Notes
Needs STR-0.
Tests use test-only routes and features for stub behaviour, so no later story has to change them.
A later story that finds a schema wrong may change `openapi.json` and the generated client, and says so in its report.
`api/app/seed/` keeps the command `python -m app.seed`.
