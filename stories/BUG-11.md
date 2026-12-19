# BUG-11: A short database outage ends the worker, with exit code 0

Severity: medium
Category: core-flow
Workaround: start the worker again, or have the host restart it whatever its exit code.

Found by: .pod/reports/STR-0-qa-20261219T181512Z.md, defect 2

- Steps: start `python -m app.worker`, then restart PostgreSQL.
- Expected: the worker reconnects, or exits with an error code, and `docs/deploy.md` says the host must restart it.
- Actual: it logs "Stopped worker on all queues" and exits 0 within about 7 seconds. A host that restarts only failed processes leaves it down. `docs/deploy.md` does not mention this. `/healthz/worker` and Sentry do report it.
