# BUG-24: bin/generate-client fails in a new shell and empties the API schema

Severity: medium
Category: prd
Workaround: run `source checks/env.sh`, then run it again; this restores the file.

Found by: .pod/reports/foundation-qa-20261219T212539Z.md

- Steps: follow `README.md` and run `bin/generate-client` in a new shell.
- Expected: the schema and the client are written.
- Actual: "Settings missing", exit 1, and `api/openapi.json` is left empty.

Fix: load the made-up settings in the script, and replace the file only after the new schema is complete.
