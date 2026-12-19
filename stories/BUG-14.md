# BUG-14: Every API call through the front end writes an error line to its log

Severity: low
Category: prd

Found by: .pod/reports/STR-1-qa-20261219T185638Z.md, defect 1

- Steps: run the built front end (`next start`) and the API, then call `/api/me` through the front end five times.
- Expected: no error line, because nothing went wrong.
- Actual: one `"level":"error"` line for each call, "MaxListenersExceededWarning: Possible EventEmitter memory leak detected. 11 close listeners added to [ServerResponse]". The calls are answered correctly, but real errors will be hard to find.
- Very likely from STR-0: STR-1 changed neither `web/proxy.ts`, the logging nor the packages. Not confirmed on STR-0's code.
- Not checked: whether memory grows, or whether these lines reach Sentry.
- QA filed this as `deploy`. The category here is `prd`, because no deploy or CI run is broken: the harm is noise in the logs.
