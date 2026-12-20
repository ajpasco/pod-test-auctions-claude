# STR-34: Show a failed check
Requirements: REQ-10
Visible: yes
Product: yes
Files: api/local/tamper.py, api/tests/log/test_tampered.py, web/components/verify-result/**, web/components/bid-log/**, bin/tamper*, README.md, web/e2e/verify-failed.spec.ts
## What
- When any check fails, the page shows ["Check failed"](../docs/mockup.html#v-mismatch), says that the log and the recorded result disagree, and names the entry.
- Each check shows Pass or Fail in words.
- The [bid log](../docs/mockup.html#v-log-failed) marks the failed entry and can still be read and saved.
- A local-only command changes one bid in a sample auction, so anyone can see this state.
## Out of scope
Repairing a log.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| One bid's maximum is changed in the database | fails properly | "Check failed" names that bid, and the log marks it |
| The recorded winner is changed but the log is not | fails properly | Only the winner-and-price check fails |
| An entry is removed | edge | The break is named at the entry after it |
| Two entries are changed | edge | Both are marked |
| **View bid log** and **Save log** after a failure | works | Both work, and the file holds the log as it is |
| The log cannot be fetched | edge | The shared message, not "Check failed" |
| Run the tamper command with production settings | fails properly | It refuses |
## Notes
Needs STR-33.
The command has to switch off the log's database trigger, so it lives in `api/local/`, outside `api/app/`, where no code may change a log entry.
Line the maximum up with its badge in the failed log (BUG-4).
