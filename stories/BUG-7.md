# BUG-7: Two sets of README commands do not work as written

Severity: medium
Category: prd

Found by: .pod/reports/STR-0-review-20261219T180904Z.md, finding 2

- Sandbox key steps: `source checks/env.sh` sets port 3100 and database `lotline_test`, and `bin/dev` keeps them. On a fresh clone that database does not exist. After `checks/test`, the app uses the database the checks empty.
- Partial test run: `cd api && ...` leaves the shell in `api/`, so the next line's `npm --prefix web` finds no `web` folder. Fixed by BUG-182 (README.md:141 now runs the `cd` in a subshell); the sandbox key steps are still open.

Fix: set `POD_PORT=3000` and `POD_DATABASE=lotline_dev` before loading the file, and put the `cd` line in parentheses.
