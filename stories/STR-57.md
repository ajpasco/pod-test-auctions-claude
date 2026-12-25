# STR-57: Proof test for security scans
Requirements: REQ-17, REQ-16
Visible: no
Product: no
Files: proof/security/**, proof/results/security/**
## What
- One command runs an OWASP ZAP scan of both apps, a secrets scan of the whole history, and pip-audit and npm audit.
- ZAP scans as a visitor, a signed-in user and an admin, over every page and endpoint.
- The reports are published in `proof/results/`, with nothing secret in them.
## Out of scope
A hired penetration test. A finding becomes a bug story.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Run all the scans | works | No high-severity finding |
| A made-up secret in a test branch's history | fails properly | The secrets scan fails and shows its place, not its value |
| A page without its security headers, on purpose | fails properly | ZAP reports it |
| A package with a known high-severity flaw, on purpose | fails properly | The audit fails and names it |
| Compare ZAP's address list with the app's routes | edge | Every page and endpoint was reached |
| Read the published reports | edge | No token, cookie or password |
## Notes
Needs STR-5, STR-36, STR-38, STR-49, STR-50, STR-51 and STR-53.
This runs last, on the finished app and only against the local `proof/` setup.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
