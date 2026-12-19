# BUG-9: bin/dev does not notice when one process ends

Severity: low
Category: prd

Found by: .pod/reports/STR-0-review-20261219T180904Z.md, finding 4

- The loop in `bin/dev` runs `kill -0` on all four process IDs at once, which succeeds while any one is alive. If the worker dies, "One of the processes ended" is not printed.
- No test covers `bin/dev`.

Fix: check each process ID separately.
