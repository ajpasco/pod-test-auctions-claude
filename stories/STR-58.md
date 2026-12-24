# STR-58: Endpoints stay compatible for one release
Requirements: REQ-31
Visible: no
Product: no
Files: bin/api-compat, checks/types, api/compat-exceptions.txt, api/tests/test_scripts.py, README.md, docs/deploy.md
## What
- `checks/types` runs `bin/api-compat` after the contract check. It compares `api/openapi.json` with the same file at the newest `release-*` tag, picked by version order, after fetching those tags from `origin` itself.
- It fails on a removed path, method or success status, a response field removed or no longer always present, a changed field type, a value removed from a response's list or a request's accepted values, a request field or query value newly required, and a tightened request limit.
- A deliberate break is one tab-separated line in `api/compat-exceptions.txt`: the baseline tag, the method and path, the change and the reason. It counts only while its tag is the newest; a stale line is printed for a later pull request to delete.
- When the tag fetch fails, it says so plainly: "cannot reach GitHub to fetch release tags", never as a type error.
- The README and `docs/deploy.md` say that `checks/types` needs the network, and how to write an exception.
## Out of scope
Checking what an endpoint does, which the schema cannot show. Stopping old category names, which a later release does with an exception line.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| An added endpoint and an added optional field | works | Passes |
| A removed path, a removed response field, a changed type, a removed accepted value, a newly required field, a tightened limit | fails properly | Fails, naming each break |
| A break with an exception line naming the newest tag | works | Passes, and prints the line it honoured |
| A line naming an older tag | edge | Excuses nothing, and is printed as stale |
| The fetch succeeds and no `release-*` tag exists | edge | Says so and passes |
| The fetch fails | fails properly | Fails with "cannot reach GitHub to fetch release tags" |
| The newest tag has no `api/openapi.json` | fails properly | Fails and says the baseline has no schema |
| Tags `release-2027-01-05-9` and `release-2027-01-05-10` | edge | The second is the baseline |
| The schema references a shared model that changed | edge | References are resolved before comparing |
## Notes
Needs STR-0.
The tests run in a scratch repository with made-up schemas, in `api/tests/test_scripts.py`.
A change to `checks/types` is a founder finding at review (AGENTS.md).
