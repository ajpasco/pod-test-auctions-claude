# BUG-10: After the API fails on one request, the next person's request can fail too

Severity: medium
Category: core-flow
Workaround: try again; it works once about 50 ms have passed.

Found by: .pod/reports/STR-0-qa-20261219T181512Z.md, defect 1

- Steps: run the built front end and the API. Stop the database, load `/` with a session cookie, then at once load it without one. An unhandled error in `GET /api/me` does the same.
- Expected: only the failing request gets a 500.
- Actual: the second request often gets a 500 too. With the database stopped, 10 of 10 signed-out pages failed this way. With a gap of 50 ms or more, none did. The front end logs `read ECONNRESET`.
- Likely cause, not proved: the API closes the connection after an unhandled error, and the front end has already reused it.
