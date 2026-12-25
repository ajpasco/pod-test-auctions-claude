# BUG-76: A reset request may still show that an email has an account, through the email sent later or during a fault

Severity: critical
Category: security

Found by: .pod/reports/BUG-72-review-20261220T073102Z.md, finding 2; .pod/reports/selling-batch-review-20261220T115427Z.md, finding 2

Accepted by the founder for this batch on 2026-12-20 (quoted in BUG-72). Fix before the first release.

- Expected: no difference. REQ-1 AC4 hides whether an email has an account.
- The email: only a known email within its limit makes the worker send one, 1 to 6 seconds after the request. If the worker shares a computer with the API, that work could slow other requests. QA saw no leak: 53% (48-58) and 44% (36-52), where 50% is chance (.pod/reports/BUG-72-qa-20261220T105036Z.md).
- Faults: in BUG-72's second round, a known email could stand out when the work took over half a second, when the database could read but not write, or when the queue refused jobs or never replied. Round 3 then matched the work for every email. QA has since checked that a broken queue leaves the answer unchanged. Nobody has timed the next request again with a broken queue, or tried the other two faults again.
- Everything was measured on one computer. No network was tested.

Fix, before the first release:

- Run the worker apart from the API, on its own computer or its own share of the processor, and say so in `docs/deploy.md`.
- Repeat QA's measures on the real host, the seconds after the request included. Its scripts are in `.pod/screenshots/BUG-72/timing/`, untracked.
- Repeat them with each of the three faults above.
- Fix any difference found, or bring it to the founder.

Owned by STR-54, by the founder's answer (Opus 5.6, for the founder, msg_0a277499a6d9): "(a), STR-54, with the plan as written. Keep it critical and open until the probe passes on the real host." The plan is in STR-54's Notes.

Correction for the record, from the same answer: the 2026-12-20 acceptance quoted in BUG-72 and in this file was the stand-in founder's, not Allan's own. Opus 5.6 is telling Allan.

The founder again (msg_9d23e5940d55, 2026-12-25): "BUG-76 stays open and critical, with STR-54, and must be fixed before the first release."
