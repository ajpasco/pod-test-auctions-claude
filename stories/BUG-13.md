# BUG-13: The sweep's test runs the sweep only once

Severity: low
Category: test

Found by: .pod/reports/STR-1-review-20261219T185245Z.md, finding 1

- Rule 28 of `rules/fastapi.md` says task tests run each task twice. `run_tasks(..., sweep=True)` in `api/tests/test_timed_work.py:33-42` queues one sweep, and the worker's own sweep is normally skipped.
- It does no harm while every `due.py` is empty, but later stories will copy this helper.

Fix: add a test that calls `run_tasks` twice and compares the rows after each run. Only adding a test needs just the `Why:` line.
