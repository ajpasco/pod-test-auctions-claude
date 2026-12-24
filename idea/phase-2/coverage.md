# Coverage of the founder's originals in Lotline

Gap analysis, revised 2026-12-23 after the outside review (`astra-gap-review.md`). A read-only pass over the Lotline project at commit f31c9c7 (main, merged 2026-12-23 10:27). BUG-179 to BUG-186 and the earlier outside review are in its working tree, uncommitted. Built stories: STR-0 to STR-34, STR-38 to STR-43, STR-46. Planned: STR-35 to STR-37, STR-44, STR-45, STR-47 to STR-57. Nothing in the project was changed, built or run.

## Totals

Rows by class. A row is one claim; a line holding several claims has rows a, b, c. `none` rows are headings, table syntax, context, estimates, citations, demo-only mechanics and proof-run instructions: lines with no claim on the app.

| Class | idea/prd.md | idea/tech-spec.md | idea/mockup-spec.md | idea/lotline-1268.json | original.jpg | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| covered | 129 | 122 | 58 | 6 | 6 | 321 |
| planned | 70 | 25 | 10 | 0 | 1 | 106 |
| bug | 35 | 19 | 18 | 0 | 1 | 73 |
| agreed | 17 | 28 | 1 | 1 | 0 | 47 |
| missing | 3 | 2 | 0 | 0 | 8 | 13 |
| changed | 10 | 10 | 2 | 7 | 17 | 46 |
| none | 56 | 60 | 14 | 7 | 0 | 137 |
| **rows** | 320 | 266 | 103 | 21 | 33 | 743 |
| **claims (rows less none)** | 264 | 206 | 89 | 14 | 33 | 606 |

**934 of 934 lines accounted for.** `idea/prd.md` 305 lines (212 with text, 93 blank), `idea/tech-spec.md` 387 lines (311 with text, 76 blank), `idea/mockup-spec.md` 79 lines (47 with text, 32 blank), `idea/lotline-1268.json` 163 lines (163 with text, 0 blank). Each of the 733 lines with text has at least one row below; a script checked it. The 201 blank lines hold nothing. `original.jpg` has no lines. Its 33 rows are the elements visible in the picture at its full 1,200 by 750 pixels.

Of the 73 `bug` rows, 14 have no BUG file yet. Each is marked "Unfiled" and points to its fix: a REQ, or a G-n defect in `prd.md` for pod-works to file. Every `missing` and `changed` row points to a REQ or a founder decision (D-n). The Destination column gives the map. C-n are corrections to planned stories.

## How each class was decided

- **covered**: built and working. The kit's PRD, spec or rules carry the claim, the code does it, and no open bug says otherwise.
- **planned**: a story not yet built owns it. Where a claim is partly built, the row is split so each part has one class.
- **bug**: built, but not working as the claim says. Evidence cites the open `stories/BUG-*.md` file (none has `Status: fixed` unless listed as fixed). Where no file exists yet, the row says "Unfiled" and cites the code.
- **agreed**: the founder's own words in `docs/prd.md` ("Founder's words", lines 3 to 254) approve the departure. Two kit lists count as his words too, because he approved after reading them: "For the founder to confirm" (KP:604-618, approval at KP:26-28) and the spec's Assumptions (KS:381-440, approval at KP:40-42). Blanket approvals alone do not count, and neither do "Smaller choices" (KP:632-652). Hosting and deployment count as agreed: "No host ... I will handle deployment" (KP:7). So do tiers he did not choose.
- **missing**: nothing in the kit or the code carries it.
- **changed**: the kit or the code does something different from the original, without the founder's words.
- **none**: no claim on the app. Demo-only mechanics of the original mockup (one browser, simulated bids, Restart demo, own codes, the demo flag) are here. The original's production boundary (M-74 to M-76) replaces them, so they are neither built nor planned, by design. So are the instructions about running the proof (P-292, P-293, P-305), which Allan's definition of the proof supersedes.

Abbreviations: KP = `docs/prd.md`, KS = `docs/spec.md`, KM = `docs/mockup.html`, RF = `rules/fastapi.md`, RN = `rules/nextjs.md`. Other paths are from the project root. `KP:295` means line 295. Rule numbers are the kit's own (RF rule 26), unless a row says "tech spec rule".

**Corrections applied during the first pass.** `idea/mockup-spec.md:19` "A notification opens the affected lot" is carried as the outbid notice (KP:295, KP:441, KM `#b-outbid`, STR-30). The bell with a red dot is classed on the picture alone (O-7, missing). The banner's copy beside a half-width picture is the kit's mockup and build breaking the kit's own PRD (KP:523), now classed as an unfiled bug.

**The sample log.** `idea/lotline-1268.json` reproduces exactly under the original formula, and the outside review checked this independently. Each `hash` is SHA-256 of the previous `hash` (64 zeros for the first) followed by the canonical JSON (sorted keys, no spaces) of that record's `{bidder, lot, seal, seq, time}`. Each `code` is `seq`, a hyphen and the first 12 characters of `hash`. 19 of 19 records match. Lotline's own formula and file shape differ (T-212a, J-9). D-1 and D-2 put both to the founder.

## Disposition of the outside review

`astra-gap-review.md`, findings 1 to 103 and its A1 to A22 table. Findings: 96 fixed, 3 rejected, 4 dropped. Each decisive claim was checked in the code or the documents before it was accepted. "Fixed" says where; "rejected" gives the evidence.

| # | Ruling | Where |
| --- | --- | --- |
| 1 | dropped | Allan's definition of the proof (2026-12-23, 16:23) supersedes P:292; row P-292 says so |
| 2 | dropped | Same, for the private dry run (P:293); row P-293 |
| 3 | dropped | Same, for the fair proof-run procedure (P:305); row P-305 |
| 4 | fixed | D-16 now covers where results go, the scripts and failures; P-31b and P-262 split (results files planned, publication changed) |
| 5 | fixed | P-36 split; the launch gate is the founder's act: D-18 |
| 6 | fixed | P-37 split; D-18 proposes one run that verifies every closed auction before launch |
| 7 | fixed | P-61 split into covered JRN-1 to JRN-4 and planned JRN-5 to JRN-7 |
| 8 | fixed | P-56e and P-200 split: invites covered, the rest planned (STR-48 to STR-50) |
| 9 | fixed | P-67 bug (BUG-42); P-68 split: bug (BUG-44) and changed (another browser asks for sign-in) under D-20b |
| 10 | fixed | P-123b bug (BUG-30) |
| 11 | fixed | P-123c changed: the 128-character limit and its message, D-20a |
| 12 | fixed | New row P-130i changed: the required location field, D-20c |
| 13 | fixed | P-130d and T-215 bug (BUG-52, BUG-53) |
| 14 | fixed | P-74 and P-130g bug (BUG-61, BUG-63, BUG-117) |
| 15 | fixed | P-55a bug; P-131a split into bug (BUG-129, BUG-130) and agreed (KP:609) |
| 16 | fixed | P-205a, P-205b and T-313 bug with the cited bugs. REQ-12 is not extended: its rule already stands, and the bugs carry the fixes |
| 17 | fixed | P-210b split: pages bug (BUG-102, BUG-121), emails changed under D-20e |
| 18 | fixed | P-140a split into covered and agreed (KP:608) |
| 19 | fixed | M-27d bug: BUG-106 and new G-2 |
| 20 | fixed | G-3: the warning's words; its trigger and cap stay agreed (KP:202-216) |
| 21 | fixed | M-3a bug, G-1; mockup screen s-lot-outbid |
| 22 | fixed | M-23c bug, G-4 |
| 23 | fixed | M-28a bug (BUG-137, BUG-143, BUG-152, BUG-174) |
| 24 | fixed | M-28b bug (BUG-116, BUG-183) |
| 25 | fixed | P-150b split: bug (BUG-11) and changed (closes once back) under D-20d |
| 26 | fixed | P-156a, P-157, M-76b bug; T-210b split into agreed and bug |
| 27 | fixed | P-75, P-132, M-19d, M-35c bug (BUG-128, BUG-168, BUG-150, BUG-163) |
| 28 | fixed | M-19e bug, G-5 (record the receipt's standing) |
| 29 | fixed | P-168a bug, G-6 (add the row when the watch or bid is made) |
| 30 | rejected | T:213 is the founder's own answer to P:169: claim, alert after 10 minutes, never resend. P:169 says sent once, not always delivered. The build follows it (api/app/notify/sending.py:42-67, due.py:16) |
| 31 | fixed | P-169 split: invites bug (BUG-31) |
| 32 | rejected | No contradiction: STR-45:10 asks Stripe before marking an order Unpaid, so a payment made in time counts, and KS:429, an approved assumption, counts one Stripe completes in the seconds before the sweep. P-285a notes it |
| 33 | fixed | P-285 split (pay planned, fee covered); BUG-171 and BUG-177 named on P-94 |
| 34 | fixed | P-249 bug (BUG-185) |
| 35 | fixed | P-189 split; D-22 asks whether the public log carries the admin's free-text reason |
| 36 | fixed | C-3 adds orders, ratings and notification rows to STR-51 |
| 37 | fixed | P-7a, P-7f, P-25a, P-191a, P-191b, P-217b bug; P-214 planned |
| 38 | fixed | G-7 adds bid-time order and no bid before opening. The $1,000,000 cap (a kit choice, KP:635) and the close time (a restart can delay it, KP:431) are not original rules and are not added |
| 39 | fixed | C-1: STR-36's closed-auction check says whether the bid won |
| 40 | fixed | M-46a bug, G-8 |
| 41 | fixed | C-2: the result shows its final fingerprint beside the copy's link and says they must match (a proposal under D-23) |
| 42 | fixed | P-245c and P-258 agreed (KP:7: the founder deploys) and listed in D-18 |
| 43 | fixed | D-19a: the founder sets the load test's window and workload |
| 44 | fixed | D-19b: probe scope (private drafts, private fields, writes) |
| 45 | fixed | D-19c: backup age and the restored states checked |
| 46 | fixed | P-257c and T-222b split; G-9 |
| 47 | dropped | pod-works' handling of the spec, not the app (and shareable as a pod-works problem). T-230 marked changed, no build |
| 48 | rejected | A contingency, not a requirement: "If it stalls, Celery with a Redis instance is the fallback" (T:72). KS:85 already names Celery or arq, with a broker, as the alternative |
| 49 | fixed | T-22, T-36b, T-96-125, T-132-145, T-146-160 split into covered and planned |
| 50 | fixed | T-80b, T-83, T-86 covered (api/app/settings.py:92-122); their integrations stay planned in the P rows |
| 51 | fixed | T-146-160c and T-171 changed; recorded under D-21 with RF rule 2's plural |
| 52 | fixed | T-199 changed, D-21 |
| 53 | fixed | C-2 puts api/app/auctions/closing.py into STR-37 |
| 54 | fixed | T-210b split into agreed (KS:407-409) and bug |
| 55 | fixed | T-214 changed, D-21 |
| 56 | fixed | T-225a bug (BUG-13). The backup task's new dump on a second run is the same result (a backup exists), so T-258 stays covered |
| 57 | fixed | T-240 changed, D-21 |
| 58 | fixed | P-255c and T-223a split into covered and agreed |
| 59 | fixed | P-251b, T-235, T-280 split into covered and agreed (BUG-139) |
| 60 | fixed | T-256 bug (BUG-107) |
| 61 | fixed | T-275 bug (BUG-86); T-288 changed, D-21 |
| 62 | fixed | T-285, T-286, T-287 bug (BUG-6) |
| 63 | fixed | T-303 changed (D-21); T-321, T-322, T-324 bug (BUG-6) |
| 64 | fixed | M-76a, T-305, T-306, T-309 bug (BUG-131, BUG-175, BUG-92) |
| 65 | fixed | T-262 bug (BUG-64) |
| 66 | fixed | T-342a bug, G-10 |
| 67 | fixed | M-7b, M-39f, J-2 reclassed none (demo-only); M-7a evidence corrected (README:55) |
| 68 | fixed | J-6 and J-7 changed under D-2; J-8b reclassed none (an inference) |
| 69 | fixed | O-1b and O-3b added, REQ-29 AC1 and AC2; Sell stays in the mockup's navigation |
| 70 | fixed | O-16b added, REQ-27 AC8 |
| 71 | fixed | O-11c added (number size), REQ-27 AC3. The title's line break follows the width, and M-63 sets its size, so no rule is added for it |
| 72 | fixed | O-20b and O-22b added, REQ-28 AC5 and AC8, with 44-px targets kept |
| 73 | fixed | O-23 widened, D-17; the mockup marks the Leica watched, as the picture does |
| 74 | fixed | REQ-18 AC1 lists every API refusal of a sent bid, the router's included; panels shown instead of a form send no bid |
| 75 | fixed | tech-spec.md: what each refusal screen must receive, under REQ-18 |
| 76 | fixed | Mockup facts taken from the seed and the build (Rolex 1304, Porsche $10,000 start, Technics 1254, lamp 1249); no hard-coded lot in REQ-18 |
| 77 | fixed | REQ-18 keeps only the original's claim; the email's content is proposal D-23, without the maximum (P:239) |
| 78 | fixed | REQ-19 and D-1 restated: the sample is read by a test-only reader; the mockup now shows the two bodies apart |
| 79 | fixed | tech-spec.md names the writer, both checkers, faults.ts, bin/tamper and the vectors; BUG-181 stays its own fix |
| 80 | fixed | tech-spec.md adds bin/log-inventory and a rebuild procedure; REQ-19 AC6 waits on them |
| 81 | fixed | D-2 lists every sample field with its options |
| 82 | fixed | REQ-20 AC2 defines start and price for every status |
| 83 | fixed | The saved-log example uses the Porsche's $10,000 start; mockup screen s-check-failed adds the wrong-code failure |
| 84 | fixed | REQ-21 pages profiles, follows every lot shown, drops the fallback label; tests past 100 |
| 85 | fixed | REQ-21 adds My listings and the own-bids cap |
| 86 | fixed | REQ-21 AC4 for the receipt and refusal dialogs |
| 87 | fixed | REQ-21 AC3 and tech-spec.md: without page, the old answer stays for one release |
| 88 | fixed | REQ-23 keeps the bell, the dot and opening the lot; the rest are proposals under D-5 |
| 89 | fixed | D-5 lists every emailed auction kind, order unpaid included, and how each reaches the bell |
| 90 | fixed | tech-spec.md: the seen mark is the newest notice the panel showed |
| 91 | fixed | Mockup: empty and overflowing panels at both widths; the Porsche notice opens the Porsche lot drawn |
| 92 | fixed | REQ-24: bids only, four bids, refreshed on a bid and on the close; tech-spec.md adds only=bids and BUG-97's snapshot |
| 93 | fixed | Mockup: Show earlier bids, a closed lot with revealed maximums, no bids; one order at every width; dialogs scroll inside |
| 94 | fixed | tech-spec.md sorts by closed_at and updates both schemas |
| 95 | fixed | The list opens the Verify result dialog on the Verify page; cancelled lots are left out (proposal, D-7) |
| 96 | fixed | Mockup uses the seed's Technics 1254 and lamp 1249 and shows the selected result |
| 97 | fixed | One Porsche time everywhere; review, receipt and My listings added; the under-a-day threshold put to the founder in D-8 |
| 98 | fixed | REQ-27 AC9 to AC11: minimum height, long title, error, watched heart, fewer than three lots, image size |
| 99 | fixed | D-10 gives a full mapping with Bicycles and Other; old values accepted for one release; the downgrade keeps later edits; mockup count and Sell form fixed |
| 100 | fixed | D-11 marks the "/" key a proposal and says a photo needs uploads; phone search shown open; D-12's scope stated |
| 101 | fixed | REQ-31 reads the baseline from the newest release tag, fetched in CI, and checks statuses and enums; exceptions need a reviewer |
| 102 | fixed | REQ-32 restated: every release that changes a file; tests for no change, failure and refusal |
| 103 | fixed | REQ-33 names both callers and Sentry's user-agent; rule numbers corrected; the support address comes in the API's answer, so RN rule 14 is unchanged |
| A1 | agreed | BUG-183 carries it |
| A2 | fixed | Finding 38 |
| A3 | fixed | Finding 79; the lot inside each fingerprint adds to BUG-181, it does not replace it |
| A4 | fixed | REQ-20 AC5 keeps BUG-184's one-snapshot rule |
| A5 | fixed | Finding 34 |
| A6 | fixed | Finding 36, C-3 |
| A7 | rejected | Finding 32 |
| A8 | fixed | Finding 28, now verified in the code: G-5 |
| A9 | fixed | Finding 29: G-6 |
| A10 | rejected | Finding 30 |
| A11 | agreed | BUG-182 carries it |
| A12 | fixed | Finding 101 |
| A13 | fixed | Finding 102 |
| A14 | fixed | Findings 78 to 80 |
| A15 | fixed | Findings 84 to 87 |
| A16 | fixed | Findings 19 and 20 |
| A17 | fixed | Kit corrections in prd.md: KM:638 still invites a seller to rate the buyer; KM:618 names rating writers to admins (the founder's no-writer rule was about public profiles, so this needs his word). Rejected for KM:528, STR-45:8 and web/components/order/order.tsx:61-62: "admins can see it" matches the founder's admins-only unpaid count (KP:192-196) and BUG-112's fix |
| A18 | fixed | Findings 43 to 45, D-19 |
| A19 | agreed | Kit process; outside this increment |
| A20 | fixed | Findings 69 to 73 and 98 to 100 |
| A21 | fixed | Findings 68 and 81 to 83 |
| A22 | agreed | Left to STR-55's measurement |

## idea/prd.md

| ID | Original (short) | Class | Evidence | Destination |
| --- | --- | --- | --- | --- |
| P-1 | Title | none | heading |  |
| P-3 | Date and author | none | metadata |  |
| P-5 | Summary | none | heading |  |
| P-7a | Auctions end fairly and anyone can check every result | **bug** | Built (STR-27, STR-33), but the checks pass logs they should fail: BUG-186, BUG-181, BUG-175; and an admin can bid: BUG-185 |  |
| P-7b | Sellers list items | covered | KP:285; STR-11, STR-14 built |  |
| P-7c | Bidders set a maximum and the app bids for them | covered | KP:400; STR-24, STR-25 built |  |
| P-7d | The price updates live | covered | KP:437; STR-29 built |  |
| P-7e | A bid in the last two minutes extends the auction | covered | KP:428; STR-27 built |  |
| P-7f | After the close anyone can confirm from the public log that no bid changed and the result followed the rules | **bug** | STR-33, STR-34 built; BUG-186, BUG-181, BUG-175 open; G-7 (two more rule checks missing) | G-7 |
| P-9a | Invite-only | covered | KP:362; STR-6, STR-7 built |  |
| P-9b | Prices in US dollars | covered | KP:258, KP:569 |  |
| P-9c | Payments only in the provider's test mode; no real money moves | planned | KP:466; STR-44 |  |
| P-9d | Public proof build: every claim in the PRD has a test that will be published | **changed** | KP:552 covers only the REQ-17 proof tests, and KP:576 makes publishing the founder's work, with no founder words. About the proof run, not the app | D-16 (no build) |
| P-11a | Core flow: find, set a maximum, watch it live, win, check on the verify page | covered | KP:356; STR-15, 25, 29, 32, 33 built |  |
| P-11b | Core flow: pay | planned | STR-44 |  |
| P-13 | Problem | none | heading |  |
| P-15 | Fixed end times reward the last-second bid | none | context (rationale) |  |
| P-17 | Roth and Ockenfels figures on last-minute bids | none | context (research) |  |
| P-18 | Shill bidding is hard to spot | none | context (rationale; the rule is P-141) |  |
| P-19 | No record bidders can check | none | context (rationale; the rule is P-188 to P-194) |  |
| P-21 | The app answers all three: extending closes, no bidding on own items, a public log | covered | KP REQ-4, REQ-3 AC6, REQ-10; STR-24, 27, 28 built |  |
| P-23 | Goals and non-goals | none | heading |  |
| P-25a | Success: auctions end fairly and every result checks out | **bug** | As P-7a: BUG-186, BUG-181, BUG-175, BUG-185 |  |
| P-25b | Success: the app passes its published production tests | planned | Tests: STR-53 to STR-57. Publishing them: D-16. Launch gate: D-18 |  |
| P-27 | Goals | none | heading |  |
| P-29 | Goal 1: a late bid extends the close; the highest maximum always wins | covered | KP:428, KP:432; STR-27, STR-32 built |  |
| P-30a | Goal 2: anyone can check any closed auction from its public log on the site | covered | KP:486; STR-33 built |  |
| P-30b | Goal 2: or with a separate verifier | planned | KP:487; STR-35 |  |
| P-31a | Goal 3: correct under simultaneous bids, timed closes and restarts | covered | api/app/auctions/bidding.py:65-161 (row lock); STR-24, STR-32 built |  |
| P-31b1 | Goal 3: the tests that show it exist and record their results | planned | STR-53 to STR-57 write scripts and results to proof/results/ |  |
| P-31b2 | Goal 3: those tests are public | **changed** | KP:576 makes publishing the founder's work (no founder words); STR-53 to STR-57 only write repository files | D-16 (no build) |
| P-32 | Goal 4: scorecard, cost and pull requests published | **changed** | KP:576 moves it to the founder's own work; no founder words. Process, not an app feature | D-16 (no build) |
| P-34 | Measures of success | none | heading |  |
| P-36a | Proof tests exist (see Published proof tests) | planned | STR-53 to STR-57 |  |
| P-36b | No failed proof tests at launch | **missing** | KP:552 repeats it, but no story or script gates a launch on it (STR-53:22-26, STR-57:22-23 run tests only). Launch is the founder's act | D-18 (no build) |
| P-37a | Closed auctions pass verification: the newest at each release, every one monthly | planned | STR-35 (bin/live-check, the newest), STR-52 (monthly restore checks every closed auction), as T-223 and T-342 define |  |
| P-37b | Every closed auction passes verification at launch | **missing** | Nothing checks every current closed auction before launch; the monthly check may come after it | D-18 (no build) |
| P-38 | At least one live auction event with invited users | **changed** | KP:576 moves it to the founder's own work; no founder words. Process, not an app feature | D-16 (no build) |
| P-40 | Non-goals | none | heading |  |
| P-42 | Non-goal: real money, payouts, shipping, taxes | covered | KP:568 |  |
| P-43 | Non-goal: buy-it-now, reserve prices, sealed bids (v2), other currencies | covered | KP:569 |  |
| P-44 | Non-goal: messages, disputes, returns, recommendations | covered | KP:570 |  |
| P-45a | Non-goal: native mobile apps | covered | KP:571 |  |
| P-45b | The web app works on phones | covered | KP:521-527; 390-px screens in KM; STR-2 built |  |
| P-46 | Non-goal: catching a seller's second account beyond what the log shows | covered | KP:572 |  |
| P-48 | Users | none | heading |  |
| P-50a | Four kinds of user | covered | KP:266-271 |  |
| P-50b | One account can both bid and sell | covered | KP:264 |  |
| P-52 | Users table header | none | table header |  |
| P-53 | Table rule | none | table syntax |  |
| P-54a | Bidder wants a fair price and always to know where they stand | covered | KP:268 |  |
| P-54b | Bidder can search, watch and bid | covered | STR-19, STR-38, STR-25 built |  |
| P-54c | Bidder can pay | planned | STR-44 |  |
| P-54d | Bidder can rate the seller | planned | STR-47 |  |
| P-54e | Bidder can verify auctions | covered | STR-33 built (receipts: STR-36 planned) |  |
| P-55a | Seller can list, edit or cancel before the first bid, and follow bids | **bug** | STR-14, 21, 22, 23 built; BUG-129 (a photo can join after the first bid), BUG-130 (Edit stays beside a lot with a bid). The lock once Live is agreed (KP:609) |  |
| P-55b | Seller can rate the buyer | agreed | KP:186-190 (sellers stop rating buyers) |  |
| P-56a | Admin can invite users | covered | STR-6 built |  |
| P-56b | Admin can remove listings | planned | STR-48 |  |
| P-56c | Admin can suspend accounts | planned | STR-49 |  |
| P-56d | Admin cannot change any bid | covered | RF rule 5; no admin code writes bids (creating one: P-199) |  |
| P-56e1 | Every admin action is logged: invites | covered | STR-9 built |  |
| P-56e2 | Every admin action is logged: removals, suspensions, restores, rating removals | planned | STR-48:9, STR-49:8, STR-50:9 |  |
| P-57a | Visitor can browse, search and read public bid logs | covered | STR-15, STR-19, STR-28 built |  |
| P-57b | Visitor can run the verifier | covered | STR-33 built on the site; STR-35 planned for the separate one |  |
| P-57c | Visitor cannot bid or sell | covered | STR-16 built (visitor message), RF rule 19 |  |
| P-59 | Journeys | none | heading |  |
| P-61a | Each journey runs start to finish: JRN-1 to JRN-4 | covered | web/e2e journeys; step defects are in their own rows |  |
| P-61b | Each journey runs start to finish: JRN-5 (pay, rate), JRN-6 (receipt lookup, separate verifier), JRN-7 (admin removal) | planned | STR-44, STR-47, STR-36, STR-35, STR-48 |  |
| P-63 | JRN-1 title | none | heading |  |
| P-65 | Open the invite link from the email | covered | STR-6, STR-7 built |  |
| P-66 | Enter display name, email and password typed twice | covered | STR-7 built |  |
| P-67 | Confirm the email from the app's message | **bug** | STR-8 built; BUG-42 ("This link won't work" after a confirmation that worked) |  |
| P-68a | Land on the browse page, signed in (same browser) | **bug** | api/app/accounts/sign_up.py:48-49 signs the joining browser in; BUG-44 (no message when another unconfirmed account is signed in) |  |
| P-68b | Land signed in when the link is opened in another browser | **changed** | STR-8:22 asks for a sign-in there instead; KP:280 still says signed in. No founder words. D-20b | D-20b |
| P-70 | JRN-2 title | none | heading |  |
| P-72 | Choose Sell | covered | STR-11 built |  |
| P-73 | Title, description, category, 1 to 8 photos, starting price, length 1/3/5/7 days | covered | KP:285; STR-10, STR-11 built |  |
| P-74 | Start now or at a set time within 7 days | **bug** | STR-14 built; BUG-61, BUG-63, BUG-117 |  |
| P-75 | Preview, then publish; shows Scheduled or Live | **bug** | STR-11, STR-14 built; BUG-128 (an opened lot stays Scheduled on open pages) |  |
| P-77 | JRN-3 title | none | heading |  |
| P-79 | Find a live auction by search or browsing | covered | STR-15, STR-19 built |  |
| P-80 | Price, time left and bid count all update live | covered | STR-29 built |  |
| P-81 | Enter a maximum and confirm; the confirmation says the most you could pay | covered | KP:420; STR-25 built |  |
| P-82 | Receipt for the accepted bid; the app bids up to the maximum | covered | STR-24, STR-25 built |  |
| P-83 | Email if someone outbids your maximum | covered | STR-41 built |  |
| P-85 | JRN-4 title | none | heading |  |
| P-87 | A bid arrives in the last two minutes | covered | STR-27 built |  |
| P-88a | The end moves to two minutes after that bid | covered | api/app/auctions/extension.py; STR-27 built |  |
| P-88b | Everyone watching sees the new end within a second | **bug** | BUG-137 (the bid review keeps counting to the old end) |  |
| P-89 | Repeats until two quiet minutes, then closes | covered | STR-27, STR-32 built |  |
| P-91 | JRN-5 title | none | heading |  |
| P-93a | The auction closes | covered | STR-32 built |  |
| P-93b | The winner and the seller get an email | covered | STR-42 built |  |
| P-94 | The winner pays within 48 hours, in test mode | planned | STR-44, STR-45. Open defects on the built order pages: BUG-177 (order link lost after sign-in), BUG-171 (Pay offered after the order is settled) |  |
| P-95a | The order shows as paid | planned | STR-44 |  |
| P-95b | The buyer rates the seller | planned | STR-47 |  |
| P-95c | The seller rates the buyer | agreed | KP:186-190 |  |
| P-97 | JRN-6 title | none | heading |  |
| P-99 | Open any closed auction and choose Verify | covered | KP:312; STR-32, STR-33 built |  |
| P-100 | Checks run in the browser, each pass or fail | covered | STR-33, STR-34 built |  |
| P-101a | Download the log | covered | STR-28 built (Save log) |  |
| P-101b | Run the separate verifier | planned | STR-35 |  |
| P-102 | A bidder confirms their receipt appears in the log | planned | STR-36 |  |
| P-104 | JRN-7 title | none | heading |  |
| P-106 | Find the listing and remove it with a reason | planned | STR-48 |  |
| P-107 | If it had bids, cancel it and email its bidders | planned | STR-48 |  |
| P-108 | Removal in the public log and the admin log | planned | STR-48 |  |
| P-110 | Auction lifecycle | none | heading |  |
| P-112 | Diagram: a late bid keeps the auction live; it closes after two quiet minutes; 8 states | covered | STR-27, STR-32 built. The diagram itself is not in the file, so its 8 states cannot be checked |  |
| P-114a | Listing statuses Scheduled, Live, Sold, Unsold, Cancelled | covered | KP:381; STR-14, 23, 32 built |  |
| P-114b | Paid and Unpaid are order statuses | planned | KP:471; STR-44, STR-45 |  |
| P-116 | Requirements | none | heading |  |
| P-118 | Each requirement has numbered criteria a test can check | covered | KP:358-564 |  |
| P-120 | REQ-1 title | none | heading |  |
| P-122a | Only an unused invite link can sign up | covered | STR-7 built |  |
| P-122b | A link works once and expires after 7 days | covered | STR-6, STR-7 built |  |
| P-123a | Display name required, 2 to 30 letters, numbers or spaces, unique | covered | KP:372; STR-7 built |  |
| P-123b | Email required, valid and unique | **bug** | STR-7 built; BUG-30 (a name-prefixed address passes the check) |  |
| P-123c | Password at least 12 characters, typed twice | **changed** | KP:374 and api/app/schemas/fields.py:47-50 also refuse more than 128 characters, and the message states only the minimum. No founder words. D-20a | D-20a |
| P-123d | Each field shows what to fix when empty or wrong | **bug** | BUG-34 (a taken name or email shows no message while another field is wrong) |  |
| P-124 | No bidding or selling until the email is confirmed | covered | STR-8 built |  |
| P-125 | Password reset by an emailed link that works for 1 hour | covered | STR-5 built |  |
| P-126 | 5 wrong passwords in 15 minutes pause sign-in for 15 minutes | covered | STR-3 built |  |
| P-128 | REQ-2 title | none | heading |  |
| P-130a | Title required, up to 80 characters | covered | KP:389; STR-11 built |  |
| P-130b | Description required, up to 2,000 | covered | KP:390; STR-11 built |  |
| P-130c | Category required, from a fixed list | covered | KP:391; STR-11 built (which list: O-21) |  |
| P-130d | Photos 1 to 8, JPEG, PNG or HEIC, up to 10 MB each | **bug** | STR-10 built; BUG-52 (a corrupt HEIC is never refused), BUG-53 (a cut download can delete a good photo) |  |
| P-130e | Starting price $1.00 to $10,000.00 | covered | KP:394; STR-11 built |  |
| P-130f | Length 1, 3, 5 or 7 days | covered | KP:395 |  |
| P-130g | Start now or within 7 days | **bug** | STR-14 built; BUG-61, BUG-63, BUG-117 |  |
| P-130h | Each field shows what to fix | covered | STR-11 built |  |
| P-130i | The listing fields named here include no location | **changed** | KP:392 and api/app/schemas/listings.py:33-49 add a required city and state of up to 60 characters. The original mockup shows and searches a location (M-17a, M-23b) but never says the seller must type one. D-20c | D-20c |
| P-131a1 | Seller can edit or cancel until the first bid | **bug** | STR-22, STR-23 built; BUG-129, BUG-130 |  |
| P-131a2 | Editing is locked once the lot is Live, even before a bid | agreed | KP:609 (for the founder to confirm) |  |
| P-131b | After the first bid only an admin can cancel | planned | STR-48 |  |
| P-132 | One status: Scheduled, Live, Sold, Unsold or Cancelled | **bug** | KP:381; BUG-128 (stays Scheduled once open), BUG-168 (bid form stays after a cancel) |  |
| P-134 | REQ-3 title | none | heading |  |
| P-136 | The app bids one increment at a time, only as far as needed | covered | api/app/auctions/price.py; STR-13, STR-24 built |  |
| P-137 | Increments $0.50, $1 from $10, $5 from $100, $25 from $1,000 | agreed | KP:20-24 (founder's extended table) |  |
| P-138a | Price is the second-highest maximum plus one increment, never above the leader's | covered | STR-13 built; tests/vectors/price.json |  |
| P-138b | With one bidder the price is the starting price | covered | STR-13 built |  |
| P-139 | Equal maximums: the earlier bid leads | covered | STR-13 built |  |
| P-140a1 | A new maximum must be at least the price plus one increment | covered | STR-24 built; api/app/auctions/price.py:58-63 |  |
| P-140a2 | The first bid may equal the starting price | agreed | KP:608 (for the founder to confirm); api/app/auctions/price.py:45-46 |  |
| P-140b | The leader can raise without raising the price | agreed | KP:606 and KP:202-216 (Leader's raise, with a capped warning). The warning's words are not agreed and are false in some cases: G-3 | G-3 |
| P-141 | A seller cannot bid on their own listing, by page or server | covered | api/app/auctions/bidding.py:76-77; STR-16, STR-24 built; proof STR-53 |  |
| P-142 | Bids cannot be withdrawn | covered | KP:417; no withdraw endpoint |  |
| P-143a | Before confirming, the bidder sees the most they could pay | covered | web/components/bid-review/bid-review.tsx:70; STR-25 built |  |
| P-143b | An accepted bid returns a receipt with its sequence number and a code | covered | STR-25 built |  |
| P-145 | REQ-4 title | none | heading |  |
| P-147a | A bid in the last 2 minutes moves the end to 2 minutes after it | covered | STR-27 built |  |
| P-147b | No limit on extensions | covered | STR-27 built |  |
| P-148 | The server's clock decides | covered | api/app/auctions/clock.py; STR-24 built |  |
| P-149 | A late bid is refused with "This auction has ended." | covered | STR-26 built |  |
| P-150a | Closes exactly once, within 1 second of its end | covered | api/app/auctions/closing.py; 250-ms loop; STR-32 built |  |
| P-150b1 | Closes exactly once even if the app restarts around that moment | **bug** | STR-32 built; BUG-11 (a short database outage ends the worker with exit code 0) |  |
| P-150b2 | Closes within 1 second of its end even then | **changed** | KP:431 closes it as soon as the app is back, however long it was down. No founder words. D-20d | D-20d |
| P-151 | At the close the highest maximum wins, price per REQ-3 | covered | STR-32 built |  |
| P-153 | REQ-5 title | none | heading |  |
| P-155a | Price, bid count and end time update on every open page within 1 second | **bug** | Unfiled. The kit's REQ-5 AC1 (KP:437) says so, but profile listings never update (web/components/profile/profile.tsx:80) and lots past the first 100 on a page get no updates (web/lib/live.ts:11, 50). See also BUG-128, BUG-169 | REQ-21 |
| P-155b | The viewer's own status updates within 1 second | **bug** | BUG-150 (says "You're winning" at the close), BUG-157 |  |
| P-156a | A dropped connection shows "Reconnecting" and catches up | **bug** | STR-31 built; BUG-173 (a silently dead connection), BUG-169, BUG-174 (pages that keep showing prices as current) |  |
| P-156b | Never shows a stale price as current | **bug** | BUG-169, BUG-173, BUG-174 |  |
| P-157 | Every viewer sees the same price and end time | **bug** | STR-29 built; BUG-87 (a countdown is wrong after the device clock changes) |  |
| P-159 | REQ-6 title | none | heading |  |
| P-161a | Search words in titles and descriptions | covered | STR-19 built |  |
| P-161b | Filter by category, price range and status (Live, Ending soon, Scheduled) | **bug** | BUG-98 (leaving a price field can lose the category choice) |  |
| P-161c | Sort by ending soonest, newest or price | covered | STR-18 built |  |
| P-162 | 24 to a page with next and previous | covered | STR-15 built |  |
| P-163 | No-results message | covered | KP:449; STR-18 built |  |
| P-165 | REQ-7 title | none | heading |  |
| P-167 | Watch or unwatch any auction and see the watchlist | covered | STR-38 built |  |
| P-168a | Emails for outbid and ending within 1 hour (watched or bid on) | **bug** | STR-41 built. The founder kept the ending-soon email for a watch or first bid in the last hour (KP:224-226), but the once-a-minute sweep (api/app/tasks.py:162-175, api/app/notify/due.py:37-80) sends none for one in the last minute. Unfiled: G-6. BUG-140 asks for a test only | G-6 |
| P-168b | Emails for won, lost, sold, unsold | covered | STR-42 built |  |
| P-168c | Email for payment received | planned | STR-44 |  |
| P-168d | Email for listing removed | planned | STR-48 |  |
| P-169a | Each auction email sent once, even when retried | covered | api/app/notify/sending.py; T-213's claim-and-alert design |  |
| P-169b | An invite email sent once, even when retried | **bug** | BUG-31 (a failed invite can still be sent, and a retry sends a second) |  |
| P-170 | Users can turn off each email except won, sold, listing removed | covered | STR-40 built |  |
| P-172 | REQ-8 title | none | heading |  |
| P-174 | The winner pays within 48 hours in test mode | planned | STR-44, STR-45 |  |
| P-175 | A payment is recorded once | planned | STR-44; proof STR-54 |  |
| P-176a | Seller fee 5%, rounded to the nearest cent | covered | api/app/payments/fees.py; STR-32, STR-43 built |  |
| P-176b | Recorded with the amount owed to the seller | covered | STR-43 built |  |
| P-176c | No money is paid out | covered | KP:568 |  |
| P-177a | Unpaid after 48 hours; the seller gets an email | planned | STR-45 |  |
| P-177b | The buyer's profile shows how many orders they left unpaid | agreed | KP:192-196 (admins only) |  |
| P-178 | Card details never reach the app | planned | STR-44 |  |
| P-180 | REQ-9 title | none | heading |  |
| P-182a | After payment the buyer rates the seller once | planned | STR-47 |  |
| P-182b | The seller rates the buyer | agreed | KP:186-190 |  |
| P-182c | 1 to 5 stars and an optional comment up to 500 characters | planned | STR-47 |  |
| P-183 | Profile shows the average, the count and the latest 20 comments | agreed | STR-46 built, narrowed by KP:158-172 (ratings received as a seller; no writer) |  |
| P-184a | Ratings cannot be edited or deleted | planned | STR-47 |  |
| P-184b | An admin can remove an abusive rating, logged | planned | STR-50 |  |
| P-186 | REQ-10 title | none | heading |  |
| P-188a | Every event (opened, bid, extended, closed, cancelled) is added in order | covered | api/app/log/entries.py:12; STR-12, 23, 24, 27, 32 built |  |
| P-188b | No entry is ever changed or deleted | covered | database trigger; STR-12 built |  |
| P-189a | Bidder 1, Bidder 2 per auction; no names or emails from bids | covered | STR-12, STR-24 built |  |
| P-189b | No names or emails in the log at all | planned | STR-48 will publish an admin's free-text removal reason (KP:503; api/app/auctions/cancelling.py:44-47), and only its length is checked (api/app/schemas/fields.py:37-41). D-22 | D-22 |
| P-190a | A live bid entry holds a sealed fingerprint of the maximum | covered | STR-12, STR-24 built |  |
| P-190b | After the close the maximums are revealed | covered | api/app/log/reveals.py; STR-32 built |  |
| P-191a | The verify page runs every check in the browser, pass or fail each | **bug** | STR-33, STR-34 built; BUG-175 (some failed checks name no entry) |  |
| P-191b | Checks: unbroken order, seals, same winner and price, no bids after the end, none from the seller | **bug** | BUG-186 (no required extension or per-bid minimum), BUG-181 (log not matched to the lot shown), BUG-175; G-7 (time order, bids before opening) | G-7 |
| P-192a | The log downloads as a file | covered | STR-28 built (Safari unproven: BUG-96) |  |
| P-192b | A separate open-source verifier gives the same results | planned | STR-35 |  |
| P-193 | A bidder enters a receipt code and sees their bid in the log | planned | STR-36 |  |
| P-194 | The final fingerprint is published outside the app | planned | STR-37 |  |
| P-196 | REQ-11 title | none | heading |  |
| P-198a | Admin invites users by email | covered | STR-6 built |  |
| P-198b | Admin removes a listing with a reason | planned | STR-48 |  |
| P-198c | Admin suspends or restores an account | planned | STR-49 |  |
| P-199 | No admin can create, change or delete a bid | **bug** | BUG-185 (an admin can place bids) |  |
| P-200a | Every admin action in an admin log that cannot be edited: invites | covered | STR-9 built; trigger |  |
| P-200b | Every admin action in that log: removals, suspensions, restores, rating removals | planned | STR-48 to STR-50 |  |
| P-201 | Removing a listing with bids cancels it and records it in the public log | planned | STR-48 |  |
| P-203 | REQ-12 title | none | heading |  |
| P-205a | A failure or 10 seconds with no answer shows "That didn't go through. Try again." | **bug** | web/lib/api/client.ts:25; BUG-26 (old tab reports success), BUG-68, BUG-69 (failures hidden) |  |
| P-205b | What they typed is kept | **bug** | BUG-36, BUG-56, BUG-106, BUG-111 (input lost or errors hidden) |  |
| P-206a | A failed bid is never shown as accepted | **bug** | BUG-183 (after a lost answer, a new amount returns the first bid's receipt as "Bid accepted") |  |
| P-206b | A receipt appears only for an accepted bid | covered | STR-26 built |  |
| P-208 | REQ-13 title | none | heading |  |
| P-210a | Prices read like $1,234.50 | covered | web/lib/format.ts:10 |  |
| P-210b1 | Pages: viewer's time zone, 12-hour clock: Dec 20, 7:05 PM EST | **bug** | web/lib/format.ts:15; BUG-102 (months in UTC on the profile), BUG-121 (locked start in the browser's format) |  |
| P-210b2 | Emails: the viewer's time zone | **changed** | Emails give New York time (api/app/notify/messages/outbid.py:13-19, won.py:27): an account has no time zone. Not in KP or KS. D-20e | D-20e |
| P-210c | Time left like 2d 4h, or 12m 30s under an hour | covered | web/lib/format.ts:29 (between an hour and a day: O-12) |  |
| P-212 | How verification works | none | heading |  |
| P-214 | Bidders need not trust the app; three mechanisms make changes detectable | planned | The chained log is built (STR-12); receipts (STR-36) and the outside copy (STR-37) are not |  |
| P-216 | Chained log: each entry carries the fingerprint of the one before | covered | STR-12 built (formula differs: T-212a) |  |
| P-217a | While live a bid shows only a sealed fingerprint; nobody sees another's limit | covered | KP:486; STR-28 built |  |
| P-217b | At the close each maximum is revealed and can be checked and recomputed | **bug** | STR-32, STR-33 built; BUG-186 (the recompute skips rules), G-7 | G-7 |
| P-218a | Every accepted bid gets a receipt | covered | STR-25 built |  |
| P-218b | After the close the final fingerprint is published outside the app | planned | STR-37 |  |
| P-218c | A missing receipt or a mismatched outside copy shows the log changed | planned | STR-36, STR-37 |  |
| P-220 | What verification cannot show | none | heading |  |
| P-222 | Cannot show two accounts are different people; the log lets people look | covered | KP:578 |  |
| P-223a | Cannot show every bid sent was accepted; a refused bid leaves no entry | covered | KP:578 |  |
| P-223b | The bidder sees the refusal and can report it | **missing** | KP:578 drops "and can report it". No report path or support address anywhere: SUPPORT_EMAIL is read only at api/app/settings.py:92; nothing in web/ or KM | REQ-18 |
| P-224 | Cannot show operators never looked at a maximum | covered | KP:578 |  |
| P-226 | Must-haves | none | heading |  |
| P-228 | These hold for every release; numbers are first-version targets | covered | KP:627 |  |
| P-230a | Invite-only with email and password | covered | KP:582; STR-3, STR-7 built |  |
| P-230b | A session ends after 30 days or at sign-out, also on the server | covered | KP:368; STR-3 built |  |
| P-232 | Data privacy | none | heading |  |
| P-234 | Privacy table header | none | table header |  |
| P-235 | Table rule | none | table syntax |  |
| P-236 | Email: the user and admins | covered | KP:588 |  |
| P-237 | Display name, listings and ratings: everyone | agreed | KP:168-172 (only ratings received as a seller) |  |
| P-238 | Bids: everyone, only as Bidder N | covered | KP:591; STR-28 built |  |
| P-239 | Maximums: no one until the close, then everyone | agreed | KP:617 (bidders see their own) |  |
| P-240 | Card details never stored | planned | STR-44 |  |
| P-241 | Passwords never readable | covered | api/app/accounts/passwords.py (Argon2) |  |
| P-243a | A user can delete their account | planned | STR-51 |  |
| P-243b | Log entries stay; nothing links the pseudonym to them | planned | STR-51 covers auction_bidders only; orders, ratings and notification rows still link (api/app/db/models.py:311-313, 346-348, 431-437). C-3 | C-3 |
| P-245a | One web app for users in the United States | covered | KP:598 |  |
| P-245b | On the host the tech spec chooses | agreed | KP:7, KP:18 (no host) |  |
| P-245c | Staging and production kept apart | agreed | KP:7 ("I will handle deployment"), KP:598. A founder-operated check: D-18 | D-18 (no build) |
| P-247 | What production-ready means | none | heading |  |
| P-249 | The server checks rights on every action | **bug** | RF rule 19 and its route test; BUG-185 (bid endpoints admit admins) |  |
| P-250a | Sign-in pause (REQ-1 AC5) | covered | STR-3 built |  |
| P-250b | At most 20 bids a minute per account | agreed | KP:112-116 (any 60 seconds); api/app/auctions/bidding.py:183 |  |
| P-250c | At most 20 invites a day | covered | STR-6 built |  |
| P-251a | No secrets in code, logs or the browser | covered | RN rule 14, RF rule 23; secrets scan |  |
| P-251b1 | Dependency and security scans on every change | covered | checks/lint |  |
| P-251b2 | Fail on any known vulnerability | agreed | One pillow advisory skipped (checks/lint:15-17), approved KP:218-234; BUG-139 removes the skip |  |
| P-251c | No high-severity findings at release | planned | STR-57 |  |
| P-252a | Pages in 2 seconds and bids in 500 ms for 95% | planned | STR-55 |  |
| P-252b | Search in 1 second with 100,000 listings | planned | STR-55 |  |
| P-253 | 1,000 watchers and 50 bids a second: nothing lost, updates within 1 second | planned | STR-55 |  |
| P-254 | An accepted bid survives restarts and deploys | covered | committed in one transaction (STR-24 built); proof STR-56 |  |
| P-255a | Backups at least daily | planned | STR-52 |  |
| P-255b | Restore tested before launch and then monthly | planned | STR-52, STR-56 |  |
| P-255c1 | Database changes can be reversed: the app's revisions | covered | checks/test round trip |  |
| P-255c2 | Database changes can be reversed: Procrastinate's | agreed | KP:40-42; RF rule 17 (a backup instead of a downgrade) |  |
| P-256a | Deploys cause no downtime | planned | KP:546; STR-56 |  |
| P-256b | A bad release rolls back within 10 minutes | planned | STR-56 |  |
| P-257a | A health check | covered | /healthz; STR-0 built |  |
| P-257b | Error alerts reach the team within 5 minutes | **bug** | BUG-23 (an alert emails once per issue, ever), BUG-16 |  |
| P-257c1 | API and worker logs hold user IDs but no other personal data | covered | api/app/observability.py |  |
| P-257c2 | Front-end logs hold user IDs but no other personal data | **bug** | Unfiled: web/instrumentation.ts:14-20 logs no user ID; web/lib/log.ts:9-12 passes printed text through. G-9 | G-9 |
| P-258 | Uptime 99.5% a month during the pilot | agreed | KP:7, KP:600: the founder's deployment runs it. A founder-operated check: D-18 | D-18 (no build) |
| P-260 | Published proof tests | none | heading |  |
| P-262a | Each proof test has a script and results | planned | STR-53 to STR-57 (proof/results/) |  |
| P-262b | Scripts and results published with the scorecard, failures included | **changed** | KP:576 makes publishing the founder's work; no founder words. D-16 | D-16 (no build) |
| P-264 | Proof table header | none | table header |  |
| P-265 | Table rule | none | table syntax |  |
| P-266 | Last-second rush | planned | KP:554; STR-53 |  |
| P-267 | Restart at the close | planned | KP:555; STR-53 |  |
| P-268 | Seller bids on own item | planned | KP:556; STR-53 |  |
| P-269 | Repeated payment event | planned | KP:557; STR-54 |  |
| P-270 | Tampered log fails on that entry, on the page and the verifier | planned | KP:558; STR-53, STR-35 (BUG-175 open for some failure kinds) |  |
| P-271 | Cross-account probes all refused | planned | KP:559; STR-54. STR-54:8,18 expects reads of public listings refused too: D-19b | D-19b |
| P-272 | Load at the close | planned | KP:560; STR-55. Its last-minute window and workload are undefined: D-19a | D-19a |
| P-273 | Search at scale | planned | KP:561; STR-55 |  |
| P-274 | Backup restore: last night's backup; every auction log verifies | planned | KP:562; STR-56, which takes the latest backup and checks closed auctions only: D-19c | D-19c |
| P-275 | Rollback within 10 minutes | planned | KP:563; STR-56 |  |
| P-276 | Security scans | planned | KP:564; STR-57 |  |
| P-278 | Out of scope, assumptions and open questions | none | heading |  |
| P-280 | Out of scope: non-goals plus bulk listing, storefronts, ads | covered | KP:566-573 |  |
| P-282 | Assumptions | none | heading |  |
| P-284 | The bidding rules are this PRD's choices | covered | KP:622-628 |  |
| P-285a | Winners pay within 48 hours | planned | STR-44, STR-45; a payment Stripe completes in the seconds before the sweep counts (KS:429, an approved assumption) |  |
| P-285b | The fee is 5% | covered | KP:627; api/app/payments/fees.py |  |
| P-286 | Maximums public after the close under pseudonyms | covered | KP:623; STR-32 built |  |
| P-287 | The tech spec picks the payment provider; test mode only | planned | KP:628; STR-44 |  |
| P-288 | Must-have numbers are first-version targets | covered | KP:627 |  |
| P-290 | Risks | none | heading |  |
| P-292 | Size risk: cost and time will be public | none | About the proof run. Superseded by Allan's definition of the proof (2026-12-23, 16:23); finding 1 dropped |  |
| P-293 | Kit gaps risk; run a private dry run first | none | About the proof run. Superseded by Allan's definition of the proof; finding 2 dropped |  |
| P-294 | Marketplace duties beyond test mode | none | context (risk) |  |
| P-295 | Name and design must be original | covered | KM notes: "No designs are copied"; name Lotline (KP:16) |  |
| P-297 | Open questions | none | heading |  |
| P-299 | Q1: product name | covered | KP:16, KP:622 (Lotline) |  |
| P-300 | Q2: where the final fingerprint is published | planned | KP:626; STR-37 (public GitHub repository) |  |
| P-301 | Q3: reveal maximums to everyone or only bidders | covered | KP:623 |  |
| P-302 | Q4: can a leader lower a maximum? No | covered | KP:415, KP:624 |  |
| P-303 | Q5: the extension stays at 2 minutes | covered | KP:625 |  |
| P-305 | How to use this PRD with pod-works (fair proof run) | none | About the proof run. Superseded by Allan's definition of the proof; finding 3 dropped |  |

## idea/tech-spec.md

| ID | Original (short) | Class | Evidence | Destination |
| --- | --- | --- | --- | --- |
| T-1 | Title | none | heading |  |
| T-3 | Date and author | none | metadata |  |
| T-5 | Chosen tier: Medium | covered | KS:3 |  |
| T-7 | Chosen stack: Next.js, FastAPI, PostgreSQL | covered | KS:5 |  |
| T-9 | Chosen host: Render | agreed | KS:7 "none yet"; KP:7 (the founder deploys; no host) |  |
| T-11 | Full tests on: GitHub | covered | KS:9; checks/test reads it |  |
| T-13 | How pod-works brings this spec in | none | instruction to pod-works (KS keeps the picks and tiers, KS:13) |  |
| T-15 | Tiers | none | heading |  |
| T-17 | Simple is recommended | agreed | the founder chose Medium (KS:3, KP:30-34) |  |
| T-19 | Tier table header | none | table header |  |
| T-20 | Table rule | none | table syntax |  |
| T-21 | Simple row | agreed | tier not chosen (KS:3) |  |
| T-22a | Medium row: front end and API deployed on their own | covered | KS:3 |  |
| T-22b | Medium row: same capacity as Simple | planned | STR-55 |  |
| T-23 | Complex row | agreed | tier not chosen |  |
| T-25 | Why Rails fits Simple | agreed | tier not chosen |  |
| T-27 | Simple: one app | none | heading |  |
| T-29 | Simple: stack, parts, hosting | agreed | tier not chosen |  |
| T-30 | Simple: what it handles | agreed | tier not chosen |  |
| T-31 | Simple: build and cost | agreed | tier not chosen |  |
| T-32 | Simple: moving up | agreed | tier not chosen |  |
| T-34 | Medium: front end and back end | none | heading |  |
| T-36a | Next.js and FastAPI with SQLAlchemy and Alembic as separate services; WebSocket updates fanned out with LISTEN/NOTIFY | covered | KS:180-200; api/app/live |  |
| T-36b1 | A Procrastinate worker runs closes and email, its queue in the same database | covered | api/app/worker.py; api/app/tasks.py |  |
| T-36b2 | The worker also publishes fingerprints and takes backups | planned | STR-37 (api/app/log/publishing.py:8-10 is a stub), STR-52 |  |
| T-37a | Medium handles the same load as Simple | planned | STR-55 |  |
| T-37b | Team fit, more owned code, Procrastinate maintainer risk, when it is outgrown | none | context (risk) |  |
| T-38 | Medium: build and cost | none | estimates, not requirements |  |
| T-39 | Medium: moving up | none | context |  |
| T-41 | Complex: services by product area | none | heading |  |
| T-43 | Complex: stack, parts, hosting | agreed | tier not chosen |  |
| T-44 | Complex: what it handles | agreed | tier not chosen |  |
| T-45 | Complex: build and cost | agreed | tier not chosen |  |
| T-46 | Complex: top tier | agreed | tier not chosen |  |
| T-48 | Recommendation | none | heading |  |
| T-50 | Recommend Simple; triggers to move up | agreed | the founder chose Medium |  |
| T-52 | Chosen: Medium; adds 6 to 24 hours and $25 | covered | KS:3 |  |
| T-54 | Picks for Medium | none | heading |  |
| T-56 | The founder may replace any pick | none | instruction |  |
| T-58 | Picks table header | none | table header |  |
| T-59 | Table rule | none | table syntax |  |
| T-60 | Next.js 16.5 App Router in TypeScript on Node.js LTS; server rendering | covered | web/package.json ("next": "^16.5.3") |  |
| T-61 | FastAPI on Python 3.14 with SQLAlchemy 2, Alembic, Pydantic | covered | api/pyproject.toml; KS:180 |  |
| T-62a | Procrastinate for email and photo variants; closes in the worker's own loop | covered | api/app/worker.py:23 (250 ms); api/app/listings/photos.py |  |
| T-62b | Procrastinate for payment events, fingerprint publishing and nightly backups | planned | STR-44, STR-37, STR-52 |  |
| T-63 | Host: Render Pro with its instance sizes, previews, zero-downtime deploys, rollback, 7 days of recovery | agreed | KP:7 (no host chosen) |  |
| T-64 | Stripe, test mode only | planned | STR-44 |  |
| T-65 | Postmark Basic | covered | api/app/notify/postmark.py |  |
| T-66 | Cloudflare R2 with presigned uploads | covered | api/app/storage.py; STR-10 |  |
| T-67 | Sentry with its Python and Next.js SDKs | covered | api/app/observability.py; KS:350 |  |
| T-68 | Fingerprint copy in a public GitHub repository, one commit per closed auction | planned | STR-37 |  |
| T-70 | Total about $134 a month | none | estimate |  |
| T-72a | Python 3.14, not 3.15, until wheels ship | covered | api/pyproject.toml; KS:399 |  |
| T-72b | Take the Next.js security release of December 15 on the 16.5 line | covered | web/package.json ^16.5.3 |  |
| T-72c | Celery with Redis is the fallback if Procrastinate stalls | none | contingency |  |
| T-74 | Founder-only settings | none | heading |  |
| T-76 | Production refuses to start until each is set | covered | api/app/settings.py; web/lib/env.ts |  |
| T-78 | APP_HOST | covered | api/app/settings.py |  |
| T-79 | API_HOST, for live updates and Stripe webhooks | covered | api/app/settings.py (webhooks: STR-44) |  |
| T-80a | MAIL_FROM: the sender address | covered | api/app/settings.py:91 |  |
| T-80b | SUPPORT_EMAIL: the support address | covered | api/app/settings.py:92. Showing it to users is P-223b |  |
| T-81 | ADMIN_EMAIL | covered | api/app/settings.py:93 |  |
| T-82 | POSTMARK_API_TOKEN | covered | api/app/settings.py |  |
| T-83 | Stripe test keys | covered | api/app/settings.py (stripe_secret_key, stripe_webhook_secret); the integration is STR-44 |  |
| T-84 | R2 settings | covered | api/app/settings.py (two buckets, KS assumptions) |  |
| T-85 | Sentry DSNs | covered | api/app/settings.py |  |
| T-86 | FINGERPRINT_REPO and its token | covered | api/app/settings.py (fingerprint_repo, fingerprint_repo_token); publishing is STR-37 |  |
| T-88 | SEAL_KEY and CSRF_SECRET generated by Render; DATABASE_URL supplied | covered | api/app/log/seals.py (Fernet); the Render part is agreed (KP:7) |  |
| T-90 | Engineering: Medium | none | heading |  |
| T-92 | Three services share one database; the browser reaches the API only for live updates | covered | KS:407 (one /ws with one-minute tickets, agreed) |  |
| T-94 | Architecture diagram | none | heading |  |
| T-96-125a | Diagram: browser, front end, API, worker, database, R2, Postmark, Sentry and their edges | covered | KS:180-200 |  |
| T-96-125b | Diagram: the Stripe webhook and GitHub commit edges | planned | STR-44 (api/app/routers/stripe_webhook.py:10-14 is a stub), STR-37 |  |
| T-127 | Code structure | none | heading |  |
| T-129 | FastAPI Bigger Applications layout; app/ for routes only | covered | api/app/main.py, routers/; web/app |  |
| T-131 | Code fence | none | syntax |  |
| T-132-145a | Front-end tree: app groups, components, client, live.ts, format.ts, env.ts, e2e, rewrites | covered | web/; the client is web/lib/api/ (D-21) and rewrites are in web/proxy.ts (KS:406, agreed) |  |
| T-132-145b | lib/verify shared with tools/verifier | planned | STR-35 |  |
| T-146-160a | API tree: dependencies, settings, routers, auctions, log, accounts, notify, db, worker, alembic, tests | covered | api/app/ |  |
| T-146-160b | payments/: Stripe Checkout and webhook handling | planned | STR-44 |  |
| T-146-160c | main.py creates the app and includes the routers, nothing else | **changed** | api/app/main.py:132-169 also registers the error handlers (RF rule 25). D-21 | D-21 (no build) |
| T-161 | tests/vectors shared by Python and JavaScript | covered | tests/vectors |  |
| T-162 | tools/verifier: node verify.mjs auction-log.json | planned | STR-35 |  |
| T-163 | load/: k6 scripts | planned | STR-55 |  |
| T-164 | render.yaml Blueprint | agreed | no render.yaml; KP:7 (no host) |  |
| T-165 | Code fence | none | syntax |  |
| T-167 | The path of one bid | none | lead-in |  |
| T-169 | The bid form posts with the session cookie and a CSRF header | covered | web/lib/api; api/app/routers/bids.py |  |
| T-170 | Next.js rewrites the call over Render's private network | agreed | web/proxy.ts (KS:406); host KP:7 |  |
| T-171 | The router checks the user, CSRF and the bid rate limit, then calls place | **changed** | The rate check is inside place (api/app/auctions/bidding.py:98, 183), and the router also queues the outbid email (api/app/routers/bids.py:41-47). D-21 | D-21 (no build) |
| T-172 | One transaction: lock, database clock, bid and sealed entry, price, extension, outbid row, NOTIFY | covered | api/app/auctions/bidding.py:65-161 |  |
| T-173 | NOTIFY delivered on commit to every API instance | covered | api/app/live |  |
| T-174 | A task after the commit sends the outbid email | covered | api/app/notify/sending.py |  |
| T-175 | The API returns the receipt | covered | STR-25 built |  |
| T-177 | Data model | none | heading |  |
| T-179 | One database; whole cents in bigint _cents columns; timestamptz in UTC | covered | api/app/db/models.py; RF data rules |  |
| T-181 | Table header | none | table header |  |
| T-182 | Table rule | none | table syntax |  |
| T-183a | users: email, name, password hash, confirmed at, admin flag, suspended at; unique email and name | covered | api/app/db/models.py:47 |  |
| T-183b | Deleting an account clears personal fields and unlinks bidder numbers | planned | STR-51 |  |
| T-184a | sessions: token hash, user, expires at; 30 days; deleted at sign-out; only the hash stored | covered | api/app/db/models.py (Session) |  |
| T-184b | sessions: device | **missing** | KS:304 and the Session model hold no device; nothing records or shows one | REQ-33 (D-15) |
| T-185 | invites: single use, 7 days | covered | STR-6 |  |
| T-186 | listings, GIN index on the search vector | covered | api/app/db/models.py:131 |  |
| T-187 | auctions: status, times, current price, leading bid, bid count, closed at; row locked | covered | api/app/db/models.py:205-219 |  |
| T-188a | auction_bidders: unique per auction | covered | api/app/db/models.py |  |
| T-188b | The user link is cleared when an account is deleted | planned | STR-51 |  |
| T-189 | bids: sequence, client token, receipt code | covered | api/app/db/models.py:244-253 |  |
| T-190 | bid_seals: encrypted salt, revealed at the close | covered | api/app/log/seals.py |  |
| T-191 | log_entries: append-only by trigger | covered | STR-12 |  |
| T-192 | watches: one per pair | covered | STR-38 |  |
| T-193 | notifications: one per user, kind and subject | covered | api/app/db/models.py:414 |  |
| T-194 | orders: one per sold auction | covered | STR-32, STR-43 (payment fields: STR-44) |  |
| T-195 | payment_events: unique event ID | planned | STR-44 |  |
| T-196 | ratings: one per order and rater, removed by | covered | api/app/db/models.py:353 (writing: STR-47) |  |
| T-197 | admin_actions: append-only by the same trigger | covered | STR-9 |  |
| T-198 | published_fingerprints: one per closed auction | planned | STR-37 |  |
| T-199 | rate_limits: one row per key and minute, counted with an upsert, no Redis | **changed** | One row per key with a window start that is replaced (api/app/db/models.py:457-464; api/app/accounts/rate_limits.py:26-35). D-21 | D-21 (no build) |
| T-200 | worker_heartbeats: every 10 seconds; a stale worker reported to Sentry | covered | api/app/ops/health.py; KS:350 |  |
| T-202 | How the hard parts work | none | heading |  |
| T-204 | Rules live in api/app/auctions and api/app/log | covered | RF rules |  |
| T-206 | Row lock per bid, database clock, client token stops double clicks | covered | api/app/auctions/bidding.py |  |
| T-207 | Price as a pure function; the browser verifier runs the same rules; shared vectors | covered | api/app/auctions/price.py; web/lib/verify/price.ts; tests/vectors |  |
| T-208 | Extensions in the same transaction with an extended entry | covered | api/app/auctions/extension.py |  |
| T-209a | Closer loop every 250 ms with SKIP LOCKED; winner, reveal, order, notifications, NOTIFY; restart-safe | covered | api/app/auctions/closing.py; api/app/worker.py |  |
| T-209b | Closing defers the fingerprint task | planned | STR-37, whose files leave out api/app/auctions/closing.py: C-2 | C-2 |
| T-210a | /ws/auctions/{id} public and read-only, Origin must be APP_HOST | agreed | KS:407 (one /ws with tickets); Origin checked in api/app/live/viewers.py:33 |  |
| T-210b1 | Messages carry price, end time and bid count; own status fetched through /api | agreed | KS:407-409: one /ws with tickets; the message adds status, title and standing (web/lib/live.ts:20-29) |  |
| T-210b2 | Reconnect with backoff, show "Reconnecting", catch up | **bug** | web/lib/live.ts; BUG-173, BUG-169, BUG-174 |  |
| T-211a | Stripe Checkout in test mode; signed webhook; repeated events skipped; out-of-order safe | planned | STR-44 |  |
| T-211b | Fees in whole cents, rounding half up | covered | api/app/payments/fees.py:8 |  |
| T-212a | Fingerprint = SHA-256 of the previous fingerprint plus the entry's canonical JSON | **changed** | api/app/log/fingerprints.py hashes one canonical JSON object with the previous fingerprint inside it, over seq, kind and data (KS:340). The founder's sample follows the original exactly: 19 of 19 hashes and codes reproduce as SHA-256 of the previous hash (64 zeros first) followed by the canonical JSON of {bidder, lot, seal, seq, time}. Lotline cannot check that file, and its entries do not carry the lot number | REQ-19 (D-1) |
| T-212b | Seal = SHA-256 of the maximum in cents and a 32-byte salt | covered | api/app/log/seals.py:20 (joined as "cents:salt hex", KS:340) |  |
| T-212c | A reveal entry publishes each maximum with its salt | covered | api/app/log/reveals.py |  |
| T-212d | Receipt = sequence number plus the first 12 characters of the fingerprint | covered | api/app/log/fingerprints.py:63 |  |
| T-212e | hashlib in Python; Web Crypto in the browser | covered | web/lib/verify/fingerprints.ts |  |
| T-212f | The same verifier runs unchanged under Node in tools/verifier | planned | STR-35 |  |
| T-212g | A task commits each final fingerprint and log to the public repository, once | planned | STR-37 |  |
| T-213 | Email once: claim, send, record; clear the claim on refusal; alert on a claim older than 10 minutes, never resent | covered | api/app/notify/sending.py; api/app/notify/due.py:16 |  |
| T-214 | Server sessions, HttpOnly cookie, Argon2; every state-changing call carries a CSRF token | **changed** | api/app/routers/auth.py:25-27 as written, but a signed-out call is checked by Origin only and the Stripe webhook is exempt (KS:342; api/app/dependencies.py:83-94). D-21 | D-21 (no build) |
| T-215 | Photos: type and size checked, presigned upload, WebP variants, HEIC | **bug** | api/app/listings/photos.py; BUG-52, BUG-53 |  |
| T-217 | Production practices | none | heading |  |
| T-219 | What is done before real users arrive | none | lead-in |  |
| T-221 | Settings refuse to start when missing; secrets kept out of the repository | covered | api/app/settings.py; web/lib/env.ts (render.yaml part agreed, KP:7) |  |
| T-222a | Sentry in all three parts; an alert email within 5 minutes | **bug** | BUG-23 (an alert emails once per issue, ever) |  |
| T-222b1 | API and worker: JSON logs with request and user IDs only; /healthz with the database; stale heartbeat reported | covered | api/app/observability.py; api/app/routers/health.py; KS:350 |  |
| T-222b2 | Front end: JSON logs with request and user IDs only | **bug** | Unfiled: G-9 (web/instrumentation.ts:14-20, web/lib/log.ts:9-12) | G-9 |
| T-223a1 | Every app revision has a downgrade; CI round trip; expand then contract | covered | checks/test; KS:366 |  |
| T-223a2 | Every revision has a working downgrade, Procrastinate's included | agreed | KP:40-42; RF rule 17 |  |
| T-223b | Render pre-deploy migration; 7 days of point-in-time recovery | agreed | KP:7 (no host) |  |
| T-223c | Nightly pg_dump to R2; monthly restore and verify every closed auction | planned | STR-52 |  |
| T-223d | ./release also takes a backup before each release | **changed** | release.config release.migrations=api/alembic/** and release:61-71 back up only when a release changes those files (KS:353). Founder words cover the wider pattern (KS:426), not skipping backups | REQ-32 (D-14) |
| T-224 | Security: sessions, Argon2, CSRF, per-user filters, admin router, input limits, upload checks, CSP, Dependabot, audits | covered | web/proxy.ts (CSP); .github/dependabot.yml (weekly); api/pyproject.toml:36 |  |
| T-225a | pytest, permission probes, every task run twice, concurrency, shared vectors, Playwright | **bug** | api/tests; web/e2e; BUG-13 (the sweep's test runs it once) |  |
| T-225b | k6 load tests for the published proof tests | planned | STR-55 |  |
| T-226a | Render deploys main after CI; previews per pull request; one-click rollback that keeps the database | agreed | KP:7; release.config release.deploy=no |  |
| T-226b | The worker catches up after a restart; all three ship from one commit | covered | api/app/worker.py; bin/deployed-commit |  |
| T-226c | The API keeps each endpoint backward-compatible for one release | **missing** | No such rule in KS, rules/ or docs/deploy.md; KS:356 keeps only the schema compatible. A rolled-back front end can call an endpoint the new API changed | REQ-31 |
| T-228 | Baseline for Story 0 | none | heading |  |
| T-230 | Copied into stories/STR-0.md | **changed** | STR-0:7 is a short copy. pod-works' handling of the spec, not the app: finding 47 dropped, no build | none (finding 47 dropped) |
| T-232 | One repository, web/ and api/, uv; bin/setup | covered | bin/setup |  |
| T-233 | checks/test runs the full suite and reads the Full tests on line | covered | checks/test; KS:366 |  |
| T-234 | Full regression is checks/test | covered | KS |  |
| T-235a | checks/lint: Ruff, ESLint, pip-audit, npm audit, bin/rules | covered | checks/lint |  |
| T-235b | pip-audit fails on any known vulnerability | agreed | One skip, KP:218-234; BUG-139 |  |
| T-236 | checks/types: mypy strict, tsc, generated client matches the schema | covered | checks/types; bin/generate-client |  |
| T-237 | Chromium only, headless, from PLAYWRIGHT_BROWSER | covered | web/playwright.config.ts |  |
| T-238 | OpenAPI check as contract test; log JSON shape pinned; Alembic round trip | covered | checks/types; api/tests (the Render step agreed, KP:7) |  |
| T-239a | render.yaml with services, health checks, private link, previews | agreed | KP:7 (no host) |  |
| T-239b | settings.py and env.ts come in Story 0 | covered | STR-0 built |  |
| T-240 | Seeds: first admin from ADMIN_EMAIL, sample auctions, --load-test | **changed** | api/app/seed/__main__.py:27-41 needs --name (KS:432, agreed) and sample auctions moved to bin/sample-data (README:23). D-21 | D-21 (no build) |
| T-242 | Rules files and release keys | none | heading |  |
| T-244 | Save each file exactly as shown | agreed | KS:438 (rules files are longer; the founder approved the plan, KP:40-42). Every original rule is kept, as checked below |  |
| T-246 | rules/fastapi.md | none | heading |  |
| T-248 | Code fence | none | syntax |  |
| T-249 | Title | none | heading |  |
| T-251 | Based on FastAPI's layout; a reviewer checks each rule | covered | rules/fastapi.md |  |
| T-253 | Layers | none | heading |  |
| T-254 | Rule 1: thin routers | covered | rules/fastapi.md (cites tech spec rule 1) |  |
| T-255 | Rule 2: rules only in auctions/ and log/ | covered | rules/fastapi.md |  |
| T-256 | Rule 3: writes only in place or close, in one locked transaction | **bug** | Five functions agreed (KS:439; rules/fastapi.md rule 5), but the load seed writes auctions directly (api/app/seed/load_test.py:97-122), which the founder refused (KP:174-178): BUG-107 |  |
| T-257 | Rule 4: db/ has no business rules | covered | rules/fastapi.md |  |
| T-258 | Rule 5: tasks give the same result twice | covered | rules/fastapi.md |  |
| T-260 | Data | none | heading |  |
| T-261 | Rule 6: money in BigInteger _cents | covered | rules/fastapi.md |  |
| T-262 | Rule 7: database clock only | **bug** | rules/fastapi.md rule 13; BUG-64 (api/app/listings/rules.py:49 reads the clock directly) |  |
| T-263 | Rule 8: Alembic only, downgrades, no edits to merged revisions, drop later | covered | rules/fastapi.md |  |
| T-264 | Rule 9: no updates or deletes on log_entries or admin_actions | covered | rules/fastapi.md |  |
| T-266 | Access and settings | none | heading |  |
| T-267 | Rule 10: current_user or require_admin | covered | rules/fastapi.md |  |
| T-268 | Rule 11: environment only in settings.py | covered | rules/fastapi.md |  |
| T-269 | Rule 12: email only by a notification row | covered | rules/fastapi.md |  |
| T-271 | Async | none | heading |  |
| T-272 | Rule 13: no blocking calls | covered | rules/fastapi.md |  |
| T-274 | Errors | none | heading |  |
| T-275 | Rule 14: named exceptions only | **bug** | rules/fastapi.md rule 26; BUG-86. The worker's catch-all (RF rule 26, api/app/worker.py:34, 50) is in D-21 |  |
| T-277 | Enforced by CI | none | heading |  |
| T-278 | Ruff with S, B, ASYNC and DTZ, and format check | covered | api/pyproject.toml:36 |  |
| T-279 | mypy strict | covered | checks/types |  |
| T-280a | pip-audit in CI | covered | checks/lint |  |
| T-280b | failing on any package with a known vulnerability | agreed | One skip, KP:218-234; BUG-139 |  |
| T-281 | Alembic round trip | covered | checks/test |  |
| T-282 | bin/rules lists files with git ls-files | covered | bin/rules.py |  |
| T-283 | Float or Numeric _cents column fails | covered | bin/rules.py |  |
| T-284 | datetime.now in auctions/ fails | covered | bin/rules.py |  |
| T-285 | os.environ outside settings.py fails | **bug** | bin/rules.py; BUG-6 (the rules check is looser than the rules) |  |
| T-286 | postmark in routers/ fails | **bug** | bin/rules.py:94-99 looks for Postmark's host and token text, not the import; BUG-6 |  |
| T-287 | updates or deletes on the append-only tables fail | **bug** | bin/rules.py checks application Python only; BUG-6 |  |
| T-288 | bare except fails | **changed** | bin/rules.py:52 accepts a suppression comment, and RF rule 26 lets the worker catch Exception. D-21 | D-21 (no build) |
| T-289 | Trigger refuses UPDATE and DELETE, with a test | covered | api/alembic; api/tests |  |
| T-291 | Reviewers check rules 1 to 5, 10 and 13 | covered | rules/fastapi.md |  |
| T-292 | Code fence | none | syntax |  |
| T-294 | rules/nextjs.md | none | heading |  |
| T-296 | Code fence | none | syntax |  |
| T-297 | Title | none | heading |  |
| T-299 | Based on the Next.js guide; a reviewer checks each rule | covered | rules/nextjs.md |  |
| T-301 | Layers | none | heading |  |
| T-302 | Rule 1: app/ holds routes only | covered | rules/nextjs.md |  |
| T-303 | Rule 2: every API call through the generated client | **changed** | Through web/lib/api/, a folder of wrappers around the generated client (RN rule 3). D-21 | D-21 (no build) |
| T-304 | Rule 3: server components by default | covered | rules/nextjs.md |  |
| T-305 | Rule 4: live only in lib/live.ts, verification only in lib/verify | **bug** | rules/nextjs.md; BUG-175 (checks duplicated in faults code) |  |
| T-306 | Rule 5: no business rules in the front end | **bug** | BUG-131 (web/components/bid-form/amount.ts, web/lib/api/bids.ts:6 repeat rules) |  |
| T-308 | Data and display | none | heading |  |
| T-309 | Rule 6: cents in; format only in lib/format.ts | **bug** | BUG-92 (time formatted elsewhere) |  |
| T-310 | Rule 7: environment only in lib/env.ts | covered | rules/nextjs.md |  |
| T-312 | Errors | none | heading |  |
| T-313 | Rule 8: the shared failure message; receipts only after acceptance | **bug** | rules/nextjs.md; BUG-26, BUG-68, BUG-69 |  |
| T-315 | Enforced by CI | none | heading |  |
| T-316 | ESLint | covered | checks/lint |  |
| T-317 | tsc strict | covered | checks/types |  |
| T-318 | npm audit high | covered | checks/lint |  |
| T-319 | Generated-client check | covered | checks/types |  |
| T-320 | bin/rules fails when | covered | bin/rules.py |  |
| T-321 | fetch with /api/ outside the client | **bug** | bin/rules.py:53-54; BUG-6 |  |
| T-322 | new WebSocket outside lib/live.ts | **bug** | bin/rules.py:75-78; BUG-6 |  |
| T-323 | Intl or toFixed outside lib/format.ts | covered | bin/rules.py |  |
| T-324 | process.env outside env.ts and next.config.ts | **bug** | bin/rules.py:101-104; BUG-6 |  |
| T-326 | Reviewers check rules 1, 3, 5 and 8 | covered | rules/nextjs.md |  |
| T-327 | Code fence | none | syntax |  |
| T-329 | release.config | none | heading |  |
| T-331 | Code fence | none | syntax |  |
| T-332 | release.deploy=no | covered | release.config |  |
| T-333 | release.migrations=api/alembic/versions/*.py | agreed | release.config has api/alembic/** (KS:426) |  |
| T-334 | release.backup=bin/backup | covered | release.config; bin/backup |  |
| T-335 | release.deployed_commit=bin/deployed-commit | covered | release.config |  |
| T-336 | release.live_check=bin/live-check | covered | release.config |  |
| T-337 | release.wait_minutes=20 | covered | release.config |  |
| T-338 | Code fence | none | syntax |  |
| T-340 | bin/backup runs the backup as a Render one-off job and waits for the dump | covered | bin/backup (Render part agreed, KP:7) |  |
| T-341 | bin/deployed-commit reads /version and compares the front end | covered | bin/deployed-commit; api/app/routers/health.py:34 |  |
| T-342a | bin/live-check: both /healthz answer 200 | **bug** | Unfiled: curl -fsS (bin/live-check:9-16) also passes a redirect. G-10 | G-10 |
| T-342b | bin/live-check: the newest closed auction passes verification | planned | STR-35 |  |
| T-343 | release.deploy stays no | covered | release.config |  |
| T-345 | Assumptions | none | heading |  |
| T-347 | The founder chose Medium with FastAPI | covered | KS:3 |  |
| T-348 | Render is a recommendation | agreed | KP:7 |  |
| T-349 | No budget; about $134 a month | none | estimate |  |
| T-350 | Founder-only settings stay pending | covered | docs/deploy.md |  |
| T-351 | Stripe, test mode only | planned | STR-44 |  |
| T-352 | Final fingerprints go to a public GitHub repository | planned | STR-37 |  |
| T-353 | Full tests on: GitHub stands | covered | KS:399 |  |
| T-354 | Python stays on 3.14 | covered | KS |  |
| T-355 | Capacity figures are estimates until the load test | planned | STR-55 |  |
| T-356 | Story counts are estimates | none | estimate |  |
| T-358 | Sources | none | heading |  |
| T-360-387 | Sources 1 to 28 | none | citations, no claims |  |

## idea/mockup-spec.md

| ID | Original (short) | Class | Evidence | Destination |
| --- | --- | --- | --- | --- |
| M-1 | Product name Lotline | covered | KP:16 |  |
| M-3a | A bidder always knows the current price, their private limit and how to check the result | **bug** | Unfiled: an outbid bidder's lot does not show their maximum (web/components/bid-form/bid-form.tsx:126-127 shows it only while leading, though api/app/listings/lot_view.py:152-155 sends it). G-1 | G-1 |
| M-3b | Porsche: a $131,000 maximum leads at $129,500 | covered | KP:424; STR-25 built |  |
| M-3c | The receipt finds that entry at once and checks the winner after the close | planned | STR-36, which marks the entry but never says whether the bid won: C-1 | C-1 |
| M-5 | Link to the live mockup; "Bidder experience · December 19, 2026" | none | metadata (the link needs a sign-in, so it could not be opened) |  |
| M-7a | Sample data: 12 live lots and one closed auction | covered | README.md:55 and api/app/seed: 12 live, one scheduled and two closed |  |
| M-7b | Demo mechanics: one browser, simulated bids, no payments, Restart demo clears local records | none | Demo-only: the original's production boundary (M-74 to M-76) replaces them; not built and not planned, as intended |  |
| M-9 | Browse and watch auctions | none | heading |  |
| M-11 | Picture: desktop catalog, featured Porsche, four lots per row | covered | STR-15, STR-20 built (the picture file is not in the project; original.jpg is the only one) |  |
| M-13a | The banner opens on the 1989 Porsche 911 Turbo | covered | KP:634 (most bids; the Porsche has 47); STR-20 built |  |
| M-13b | Title, bid, countdown, View auction and heart sit over the dark left side of the photo; subject clear on the right | **bug** | Unfiled. KP:523 says the same, but KM .feat>svg is 52% wide and web/components/featured-banner/featured-banner.module.css:16-24 put the copy on a solid dark half beside a half-width photo | REQ-27 AC1 |
| M-13c | Carousel controls cycle through the Porsche, Rolex and Eames chair | covered | STR-20 built |  |
| M-15a | Live auctions sorted by Ending soon at first | covered | STR-18 built |  |
| M-15b | Card: photo, heart upper right, countdown lower left | covered | STR-15 built |  |
| M-15c | Title, public price and bid count under the image | covered | STR-15 built |  |
| M-15d | Update the clock every second | **changed** | It ticks each second (web/components/countdown) but over an hour it reads "3h 16m" (web/lib/format.ts:35), so it visibly changes once a minute. Goes with O-12 | REQ-26 (D-8) |
| M-15e | Timer turns red below 15 minutes | covered | KP:440; STR-15 built |  |
| M-17a | Search the current view by title, category, lot number or location | covered | KP:445; STR-19 built |  |
| M-17b | Hide the banner while searching or browsing closed lots | covered | KP:451; STR-20 built |  |
| M-17c | One category, price bounds and an optional next-hour filter combine | covered | KP:446; STR-18 built (BUG-98, see P-161b) |  |
| M-17d | Most bids, Lowest price, Highest price sorts | covered | KP:447; STR-18 built |  |
| M-17e | Nothing matches: offer Clear filters | covered | KP:449; STR-18 built |  |
| M-19a | The heart toggles without opening the lot | covered | STR-38 built |  |
| M-19b | The heart stays in sync across cards, banner and lot | covered | STR-38 built |  |
| M-19c | My bids holds every lot the bidder entered | covered | STR-39 built |  |
| M-19d | Labels Leading, Outbid, Won, Lost | **bug** | STR-39 built; BUG-163 (the old label shows briefly at a close) |  |
| M-19e | A notification opens the affected lot | **bug** | KP:295, KP:441; STR-30 built. A lead shorter than one live update is missed (web/components/live-provider/live-provider.tsx:139-150 needs an observed lead; bid-form.tsx:84-89 does not record the receipt's). Unfiled: G-5. The bell in the picture is O-7 | G-5 |
| M-21 | Place a maximum bid | none | heading |  |
| M-23a | The lot opens in a dialog over the catalog | covered | STR-16 built |  |
| M-23b | Desktop left: photo, zoom, description, location | covered | STR-16, STR-17 built |  |
| M-23c | Desktop right: status, lot number, category, title, price, countdown, increment, bid form | **bug** | STR-16, STR-25 built. The increment is not updated live (web/lib/live.ts:91-97 keeps the page's; lot-dialog.tsx:105-106). Unfiled: G-4 | G-4 |
| M-23d | Desktop right also shows the bid history | **bug** | Unfiled. KP:524 requires it, but stories/STR-16.md:9 and web/components/lot-dialog/lot-dialog.tsx:72 show only a bid count that opens a separate log dialog | REQ-24 |
| M-23e | Phone: photo, bidding controls, description | covered | KP:522; STR-16 built |  |
| M-25 | Picture: lot 1308 with $131,000 entered against $128,500 | covered | KM b-lot; STR-25 built |  |
| M-27a | Prefill one increment above the higher of the price and the bidder's last maximum | **bug** | BUG-152 (the field keeps the old minimum after someone else bids) |  |
| M-27b | Plus and minus move by one increment | covered | KP:418; STR-25 built |  |
| M-27c | Accept whole US dollar amounts at or above the minimum | agreed | KP:607 (cents accepted) |  |
| M-27d | Keep wrong input visible and explain the range beside the field | **bug** | STR-25 built; BUG-106 (a range whose minimum is above its maximum); and, unfiled, G-2 (the message names a different range from the one checked, bid-form.tsx:68-70) | G-2 |
| M-28a | Review shows lot, current bid, private maximum, time left and the demo notice | **bug** | STR-25 built; BUG-137, BUG-143, BUG-152, BUG-174 (stale bid or time) |  |
| M-28b | Edit bid restores the amount | **bug** | STR-25 built; BUG-116 (the changed amount after a moved price), BUG-183 |  |
| M-28c | Only Confirm bid submits; it is disabled while pending | covered | STR-25 built |  |
| M-29a | An accepted bid gets a receipt even when another bidder remains ahead | covered | KP:422; STR-25 built |  |
| M-29b | Show the bidder's maximum and the public price separately | covered | web/components/bid-receipt/bid-receipt.tsx:44-72 |  |
| M-29c | View lot when leading, Raise bid when outbid | covered | web/components/bid-receipt/bid-receipt.tsx:79 |  |
| M-29d | Check receipt beside them | planned | STR-36 |  |
| M-31 | Picture: mobile catalog, bid review and receipt | covered | KM 390-px screens; STR-25 built |  |
| M-33a | Lot 1308 at $128,500 with a $500 increment; leader's hidden $129,000; $131,000 leads one increment above it | covered | KP:424 ($500 from the agreed table, KP:411); tests/vectors |  |
| M-33b | A tie at $129,000 favours the earlier bidder | **bug** | Unfiled. The rule is built (STR-13) and KP:422 promises a receipt while another bidder is still ahead, but the tying bidder's receipt says "Another bidder's maximum is higher." (web/components/bid-receipt/bid-receipt.tsx:41), which is false | REQ-22 |
| M-33c | Count only each bidder's highest maximum | covered | KP:413; STR-13 built |  |
| M-35a | A bid with under two minutes left resets the clock to two minutes | covered | STR-27 built |  |
| M-35b | Show the extension on the receipt | covered | web/components/bid-receipt/bid-receipt.tsx:48-70; STR-27 built |  |
| M-35c | At the close, bid entry gives way to winning price, winner and Verify result | **bug** | STR-32 built; BUG-150 (a just-outbid page says "You're winning"), BUG-168 |  |
| M-35d | A late confirmation is refused with no receipt | covered | STR-26 built |  |
| M-37 | Verify a bid or a result | none | heading |  |
| M-39a | Open Verify a bid from the navigation | planned | STR-36 (web/lib/features/verify.ts ready: false) |  |
| M-39b | Or Check receipt from a confirmation | planned | STR-36 |  |
| M-39c | Accept a pasted code or a saved receipt | planned | STR-36 |  |
| M-39d | Code: bid sequence, hyphen, first 12 characters of the entry's fingerprint | covered | api/app/log/fingerprints.py:63; STR-25 built |  |
| M-39e | In a copyable, monospaced field | **bug** | BUG-95 (neither the receipt nor the log uses a monospaced font) |  |
| M-39f | Each demo makes its own codes | none | Demo-only (M-74 to M-76) |  |
| M-41 | Picture: live receipt check, verified closed result, revealed log | planned | closed result and log built (STR-33, STR-28); live receipt check STR-36 |  |
| M-43 | Table header | none | table header |  |
| M-44 | Table rule | none | table syntax |  |
| M-45a | Live receipt: bid number, recorded time, fingerprint check, time to close | planned | KP:490; STR-36 |  |
| M-45b | Other maximums appear as Sealed | covered | KP:486; STR-28 built |  |
| M-46a | Closed result: revealed maximums, whether each matches its seal, winner, final price | **bug** | KP:491. The result shows the top two maximums and one line for all seals (web/components/verify-result/verify-result.tsx:129-191); each maximum's own check is only in the bid log. Unfiled: G-8 | G-8 |
| M-46b | View bid log lists the newest bid first | covered | STR-28 built |  |
| M-47 | Unknown code: keep it, explain, let the bidder retry | planned | KP:492; STR-36 |  |
| M-48 | Mismatch: Check failed, the log and result disagree, log kept open | covered | KP:493; STR-34 built |  |
| M-50a | Save log downloads JSON | covered | STR-28 built (Safari unproven: BUG-96) |  |
| M-50b | Live export leaves out maximums and salts; closed export has both | **bug** | BUG-184 (a download at the moment of closing can mix the two) |  |
| M-50c | The demo checks one device's records and cannot prove an outside copy agrees | planned | The demo part is demo-only; the outside copy is STR-37 |  |
| M-52 | Layout and visual system | none | heading |  |
| M-54 | Table header | none | table header |  |
| M-55 | Table rule | none | table syntax |  |
| M-56a | 961 px and up: 4 columns, full navigation, inline search | covered | KP:521-522; STR-2, STR-15 built |  |
| M-56b | 961 px and up: the copy over the photo | **bug** | Unfiled; same as M-13b | REQ-27 AC1 |
| M-57 | 741 to 960 px: 3 columns, navigation in a menu, search visible | covered | KP:521-522; STR-2 built |  |
| M-58 | 671 to 740 px: 2 columns, search as an icon, lot details stacked, categories scroll | covered | KP:521-522; STR-2, STR-16, STR-18 built |  |
| M-59 | 670 px and below: photo above copy on dark, both carousel buttons | covered | KP:523; STR-20 built |  |
| M-61a | Centre the page within 1,440 px | covered | web/styles/global.css:9-16 |  |
| M-61b | At 1,440: about 78 px margins, 80 px header, 26 px before the banner, 22 px between cards | covered | global.css, site-header.module.css:6, catalog.module.css:4 |  |
| M-61c | At 390: 16 px margins, 67 px header, 14 px column gap | covered | global.css:18, site-header.module.css:80, catalog.module.css:16 |  |
| M-63a | Geist with tabular digits | covered | web/styles/fonts; KP:651 |  |
| M-63b | Banner title near 58 px, section titles 32, card titles 17 | covered | web/styles/tokens.css |  |
| M-63c | White surfaces, #171719 text, #69696E secondary, #F44223 primary actions | covered | web/styles/tokens.css (text colour on the red: O-13) |  |
| M-63d | Green success and orange outbid, always with words or icons | covered | KP:527; web/components/tag |  |
| M-65a | 22 px banner corners, 16 px card corners, pill actions | covered | web/styles/tokens.css |  |
| M-65b | Lot dialog up to 970 px, smaller dialogs 472 | covered | KP:525; STR-16 built |  |
| M-65c | At most 90% of the visible height, scrolling inside | covered | KP:525 |  |
| M-65d | Named icon buttons, visible focus, Escape closes, reduced motion | covered | KP:525, KP:527; web/styles/global.css |  |
| M-67 | Handoff checks | none | heading |  |
| M-69 | Cameras and a $2,600 limit leave the Hasselblad; save, reload, it is in Watchlist | covered | KP:452; STR-18, STR-38 built |  |
| M-70 | Porsche bid: 47 to 48 bids, one copyable receipt, leading at $129,500, rival maximums hidden | covered | KP:424; STR-25, STR-28 built |  |
| M-71a | Technics sale: nine entries match; $790 beats $770 at a $10 increment, $780 | covered | KP:494; STR-33 built |  |
| M-71b | Reached under Verify a bid, by selecting the Technics | **changed** | Verify a bid (STR-36, KM b-verify) takes a code or a saved receipt only; a closed result is reached from its lot's Verify result | REQ-25 (D-7) |
| M-72 | 1,440, 768 and 390 px give 4, 3 and 2 columns; no sideways scrolling | covered | KP:521; STR-15 built |  |
| M-74 | Production boundary | none | heading |  |
| M-76a | The server decides acceptance, increments, price, time and closing | **bug** | KS:285; BUG-131 (rules repeated in the front end), BUG-92 |  |
| M-76b | Show Reconnecting during cuts and refresh on recovery | **bug** | STR-31 built; BUG-173, BUG-169 |  |
| M-76c | Issue a receipt only after acceptance | covered | STR-26 built |  |
| M-76d | The closed log and final fingerprint need an independent published copy | planned | STR-37 |  |
| M-78 | The mockup covers the bidder only; the rest is outside this handoff | none | scope note of the original mockup |  |

## idea/lotline-1268.json

| ID | Original (short) | Class | Evidence | Destination |
| --- | --- | --- | --- | --- |
| J-1 | Opening brace | none | JSON syntax |  |
| J-2 | "demo": true | none | Demo-only marker (M-74 to M-76); Lotline's files are never demo files |  |
| J-3 | "lot": 1268 | covered | api/app/log/public_log.py:85 (lot) |  |
| J-4 | "title": "Leica M6 Classic" | covered | api/app/log/public_log.py:86 (title) |  |
| J-5 | "start": 2425, the starting price, whole dollars | **changed** | No top-level start; it sits in the opened entry as data.start, in cents (api/app/auctions/opening.py:39) | REQ-20 (D-2) |
| J-6 | "step": 25, an increment set for this lot | **changed** | The file has no step. The founder agreed the increment table (KP:20-24), not leaving the field out. D-2 | REQ-20 (D-2) |
| J-7 | "closed": false | **changed** | The file has a status word, not a closed Boolean (api/app/log/public_log.py:44). D-2 | REQ-20 (D-2) |
| J-8a | "price": 2875, the current price in a live export | **changed** | The file gives price only once sold (api/app/log/public_log.py:98), in cents | REQ-20 (D-2) |
| J-8b | Price is the start plus one $25 step per outbid (2425 + 18 x 25) | none | An inference from the numbers, not a claim the file makes; P-138 sets the price rule |  |
| J-9 | "bids": a list of bid records only | **changed** | The file lists every entry (opened, bid, extended, revealed, closed) with kind, data, previous and hash (api/app/log/public_log.py:124-131; KS:340) | REQ-20 (D-2) |
| J-10 | First bid record opens | none | JSON syntax |  |
| J-11 | "bidder": the bidder number | covered | data.bidder (api/app/auctions/bidding.py:118) |  |
| J-12 | "seq": the bid's number among the bids | **changed** | The file's seq counts every log entry; the bid number is data.bid (api/app/auctions/bidding.py:117) | REQ-20 (D-2) |
| J-13 | "time": milliseconds since 1970 | covered | data.time (api/app/auctions/clock.py:27) |  |
| J-14 | "seal": 64 hex characters | covered | data.seal (api/app/log/seals.py:20) |  |
| J-15 | "hash": 64 hex characters | covered | entry hash (api/app/log/public_log.py:130) |  |
| J-16 | "code": the receipt code, like 1-4b19e7e99b7c | **changed** | The file has no code (KS:340 says so; BUG-97 records it) | REQ-20 (D-2) |
| J-17 | First bid record closes | none | JSON syntax |  |
| J-18-161 | Bids 2 to 19 with the same fields; all values in the sample (bidders, times, seals, hashes) | agreed | KS:417: the sample's values will not be reproduced (the founder approved the plan, KP:40-42). The hashes and codes themselves follow the original formula, 19 of 19 (see T-212a) |  |
| J-162 | Closing bracket | none | JSON syntax |  |
| J-163 | Closing brace | none | JSON syntax |  |

## original.jpg (the founder's home page picture)

Elements read from `.pod/demo/mockup-compare/original.jpg` (1,200 by 750 pixels), compared with `built.png` in the same folder, `docs/mockup.html` and the code. Sizes are measured on the picture and are approximate.

| ID | Original (short) | Class | Evidence | Destination |
| --- | --- | --- | --- | --- |
| O-1a | Logo: a red slanted "L" mark before "Lotline" | **missing** | The header shows the word only (web/components/site-header/site-header.tsx; KM .logo). web/app/icon.svg is the browser-tab icon | REQ-29 (D-11) |
| O-1b | The wordmark is large and bold, about 28 px at 1,200 | **changed** | 17 px (KM .logo var(--t3); web/components/site-header/site-header.module.css) | REQ-29 (D-11) |
| O-2 | Header 80 px tall with a rule under it | covered | web/components/site-header/site-header.module.css:6 |  |
| O-3a | First navigation item reads "Auctions" | **changed** | It reads "Live auctions" (web/lib/features/browse.ts) | REQ-29 (D-11) |
| O-3b | The current item's red underline sits on the header's bottom rule | **changed** | The underline sits under the 44-px link, mid-header (KM .top nav a[aria-current]; site-header.module.css) | REQ-29 (D-11) |
| O-4 | Navigation: Watchlist and My bids | covered | web/lib/features/watchlist.ts, my-bids.ts |  |
| O-5a | Navigation: Verify a bid | planned | STR-36 (web/lib/features/verify.ts ready: false) |  |
| O-5b | Verify a bid carries a shield icon | **missing** | No icon in KM or web/components/site-header | REQ-29 (D-11) |
| O-6a | Search field "Search auctions" in the header | covered | web/components/search-box |  |
| O-6b | The search field shows a "/" key hint (press / to search) | **missing** | No hint and no key handler (web/components/search-box/search-box.tsx) | REQ-29 (D-11) |
| O-6c | The search field is wide, about 355 px at 1,200 | **changed** | 220 px (web/components/search-box/search-box.module.css:6) | REQ-29 (D-11) |
| O-7 | A bell with a red dot beside the account button | **missing** | No bell in KM, KP or web/. The outbid notice (M-19e) disappears once closed; nothing keeps it | REQ-23 (D-5) |
| O-8 | Account button: a round photo with a menu arrow | **changed** | Initials in a dark circle, no arrow (KM .av; web/components/site-menu). The originals give users no photo anywhere | REQ-29 (D-11) |
| O-9 | Banner: the photo fills it; its left side darkens under the copy | **bug** | Unfiled; same as M-13b (KP:523) | REQ-27 AC1 |
| O-10 | Banner label "FEATURED AUCTION" with a red dot | **missing** | Not in KM or web/components/featured-banner | REQ-27 (D-9) |
| O-11a | Banner: title on two lines, Current bid and Ends in | covered | STR-20 built |  |
| O-11c | Current bid and Ends in values are larger than their labels, about 22 px | **changed** | 17 px (KM .nums b var(--t3); featured-banner.module.css) | REQ-27 (D-9) |
| O-11b | A thin divider between Current bid and Ends in | **missing** | Not in KM or the build | REQ-27 (D-9) |
| O-12 | Banner countdown with seconds: 02h 25m 37s | **changed** | Reads 3h 16m (web/lib/format.ts:35; KP:517 "3h 20m under a day"); idea/prd.md:210 gives no form between an hour and a day | REQ-26 (D-8) |
| O-13 | View auction: red pill with white text | **changed** | Dark text (#171719) on the red (KP:650; web/styles/tokens.css --on-brand), chosen for contrast, a kit choice with no founder words | REQ-30 (D-12) |
| O-14 | Banner heart: an outlined circle on the photo | **changed** | A white filled circle (web/components/featured-banner) | REQ-27 (D-13) |
| O-15 | Carousel dots: three, the current one longer | **missing** | Not in KM or web/components/featured-banner | REQ-27 (D-9) |
| O-16a | Previous and next round buttons at the banner's lower right | covered | STR-20 built |  |
| O-16b | They are translucent dark circles with a fine light outline and white arrows | **changed** | Opaque light buttons (web/components/featured-banner/featured-banner.module.css:74-86; KM .arrows .ib) | REQ-27 (D-9) |
| O-17 | Banner about 350 px tall at 1,200; the first cards show within a 750-px-high window | **changed** | At least 440 px (featured-banner.module.css:8) plus the open filter row: cards start near 790 px (.pod/demo/mockup-compare/index.html) | REQ-27 (D-9) |
| O-18 | "Live auctions" heading with a red live icon | **missing** | Plain heading in KM and web/components/catalog | REQ-28 (D-10) |
| O-19 | A Filters button (sliders icon) and an "Ending soon" sort menu on the heading's line | **changed** | KP:446 and the build show Show, Sort by, Lowest price and Highest price as open fields in their own row (web/components/catalog-controls) | REQ-28 (D-10) |
| O-20a | Category chips with icons; the first reads "All items" with a grid icon | **changed** | Text-only chips; the first reads "All" (web/components/catalog-controls) | REQ-28 (D-10) |
| O-20b | Unselected chips are light grey, with no border | **changed** | White with a grey border (KM .chip; catalog-controls) | REQ-28 (D-10) |
| O-21 | Categories: Watches, Cameras, Design, Fashion, Cars, Music | **changed** | Ten others: Cars, Watches, Cameras, Furniture, Audio, Instruments, Lighting, Bicycles, Art, Other (KP:633, a kit choice; api/app/schemas/listings.py) | REQ-28 (D-10) |
| O-22a | Four cards a row; white round heart at the top right; a watched heart is filled red | covered | STR-15, STR-38 built |  |
| O-22b | The heart's white circle is about 36 px, about 13 px in from the corner | **changed** | 44 px, 8 px in (KM .heart). REQ-14 AC7's 44-px target can stay around a smaller circle | REQ-28 (D-10) |
| O-23 | Sample lots shown as photographs: a watch, a watched Leica, sneakers, an Eames chair | **changed** | The sample data uses drawings (api/app/seed/photos) and has no sneakers or Fashion lot. Sample content, not a product rule | D-17 (no build) |

## The comparison page

`.pod/demo/mockup-compare/index.html` lists the same picture elements as the O rows. Two disagreements:

- It gives the build's navigation as "Live auctions · Watchlist · My bids · Verify a bid · Sell". Verify a bid is not built (`web/lib/features/verify.ts`, `ready: false`, STR-36), and `built.png` shows Live auctions, Watchlist and Sell.
- It says the PRD has no in-app notifications. REQ-5 AC5 (KP:441) has the outbid notice, built in STR-30. What is missing is the bell that keeps notices (O-7).
