# STR-59: A backup before every release
Requirements: REQ-32, REQ-16
Visible: no
Product: no
Files: release.config, bin/backup, api/tests/test_scripts.py, api/tests/ops/test_backup.py, README.md, docs/deploy.md
## What
- `release.config` sets `release.migrations=**/*`, so `./release merge` takes a backup, and waits until it is stored, before every release that changes any file.
- A release that changes no file takes no backup and deploys nothing new.
- `bin/backup` exits with an error when the dump is not stored, so `./release` stops before merging.
- The README and `docs/deploy.md` say that every release now needs the production database and R2 settings on the computer that runs it.
## Out of scope
Testing `./release` itself, a kit file: that a failed backup stops the merge is the kit's to test.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| A release that changes only `web/` | works | The comparison finds a change |
| A release that changes only `api/alembic/` | works | The comparison finds a change |
| A release that changes only a file in the top folder | edge | The comparison finds a change |
| A release that changes only a file whose name starts with a dot | edge | The comparison finds a change |
| The last release and `main` are the same | edge | No change, so no backup |
| `bin/backup` when the dump is not stored | fails properly | Exits with an error and says so, with no password in the output |
| `bin/backup` when the dump is stored | works | Names the stored file and exits 0 |
## Notes
Needs STR-52.
The tests read the pattern from `release.config` and run, in a scratch repository, the comparison `./release` makes: `git diff --quiet <last release> <main> -- ':(top,glob)<pattern>'`.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
