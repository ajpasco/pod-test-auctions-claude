# BUG-76: A reset request may still show that an email has an account, through the email sent later or during a fault

Severity: critical
Category: security

Found by: .pod/reports/BUG-72-review-20261220T073102Z.md, finding 2; .pod/reports/selling-batch-review-20261220T115427Z.md, finding 2

Allan, 2026-12-25 about 15:12 EST, word for word: "yes 1-4". The question he answered (msg_560934ea7999, parts about other work left out): "Do you approve 1 to 4: merging Claude batch 13 into main with BUG-256, BUG-267 and BUG-76 open, having the Claude team work on those three next with the Stripe account rule added to the PRD, sending the correction [...]?" Fix before the first release.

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

In batch 14, Opus 5.6, for the founder (msg_560934ea7999): "BUG-76: STR-54 as planned: worker apart from the API, and the timing probe. It stays critical and open until the probe passes on the real host."

Opus 5.6, for the founder (msg_2021c0b5462c): a pass of the launch check (`proof/access/on-host`) counts only from a version where BUG-284 is fixed. Until then BUG-76 stays critical and open, whatever a run says.

STR-54 merged into batch/release-prep by PR #138 (7bd0576, 2026-12-26): worker apart from the API in docs/deploy.md, `proof/access/reset_timing` and the launch check `proof/access/on-host`. BUG-76 stays critical and open until on-host passes on the real host at a version with BUG-284 fixed.
