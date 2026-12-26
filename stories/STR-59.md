# STR-59: A backup before every release
Requirements: REQ-32, REQ-16
Visible: no
Product: no
Files: bin/backup, api/tests/test_scripts.py, api/tests/ops/test_backup.py, README.md, docs/deploy.md
## What
- `release.config` already sets `release.migrations=**/*` (deb9592), so `./release merge` takes a backup, and waits until it is stored, before every release that changes any file. This story reads that line and does not change the file.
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
`release.config` is the founder's file and is not in this story's Files (Opus 5.6 for the founder, msg_93bf48d9fb1d, under the founder's delegation of 2026-12-24: "Only the founder changes that file."). If the build finds it must change, it stops and says so.
The tests read the pattern from `release.config` and run, in a scratch repository, the comparison `./release` makes: `git diff --quiet <last release> <main> -- ':(top,glob)<pattern>'`.
