role: final-qa
story: requirements-28-32
provider: codex
model: gpt-6.3-astra
effort: medium
sandbox: full
started: 2026-12-31T00:17:35Z
finished: 2026-12-31T00:23:33Z
exit: 0
commit: b18156a4ea2265e4916883811200bf1c4c688e0a
tokens: input=2756316 cached=2679680 cache_write=0 output=12590
turns: 1
cost_usd: 2.19
verdict: changes
commits:
tests:
screenshots: .pod/screenshots/requirements-28-32/Closed-1280.png .pod/screenshots/requirements-28-32/Closed-390.png .pod/screenshots/requirements-28-32/Ending-soon-1280.png .pod/screenshots/requirements-28-32/Ending-soon-390.png .pod/screenshots/requirements-28-32/Live-1280.png .pod/screenshots/requirements-28-32/Live-390.png .pod/screenshots/requirements-28-32/Scheduled-1280.png .pod/screenshots/requirements-28-32/Scheduled-390.png .pod/screenshots/requirements-28-32/admin-1280.png .pod/screenshots/requirements-28-32/adminheader-1280.png .pod/screenshots/requirements-28-32/adminheader-390.png .pod/screenshots/requirements-28-32/browse-1280.png .pod/screenshots/requirements-28-32/browse-390.png .pod/screenshots/requirements-28-32/browse-961.png .pod/screenshots/requirements-28-32/combined-1280.png .pod/screenshots/requirements-28-32/combined-390.png .pod/screenshots/requirements-28-32/dark-1280.png .pod/screenshots/requirements-28-32/dark-390.png .pod/screenshots/requirements-28-32/error-1280.png .pod/screenshots/requirements-28-32/error-390.png .pod/screenshots/requirements-28-32/fashion-1280.png .pod/screenshots/requirements-28-32/fashion-390.png .pod/screenshots/requirements-28-32/heart-1280.png .pod/screenshots/requirements-28-32/menu-390.png .pod/screenshots/requirements-28-32/menu-740.png .pod/screenshots/requirements-28-32/music-1280.png .pod/screenshots/requirements-28-32/music-390.png .pod/screenshots/requirements-28-32/out-1280.png .pod/screenshots/requirements-28-32/priya-1280.png .pod/screenshots/requirements-28-32/results-1280.png .pod/screenshots/requirements-28-32/results-390.png .pod/screenshots/requirements-28-32/search-390.png .pod/screenshots/requirements-28-32/search-740.png .pod/screenshots/requirements-28-32/sell-1280.png .pod/screenshots/requirements-28-32/sell-390.png .pod/screenshots/requirements-28-32/shift-1280.png .pod/screenshots/requirements-28-32/shift-390.png .pod/screenshots/requirements-28-32/suspended-1280.png .pod/screenshots/requirements-28-32/theo-1280.png .pod/screenshots/requirements-28-32/unconfirmed-1280.png .pod/screenshots/requirements-28-32/visitor-1280.png
---
Conflicts: none

## Scope and evidence

Local b18156a, bin/setup and sample-admin, sample-data, dev after resetting pod_requirements_28_32. Chromium at 1280 and 390 CSS pixels plus breakpoint checks, ports 20320–20322. All accounts, storage and mail local. Screenshot stems below refer to the widths in the header. Trusted PRD and mockup v-browse, b-browse, b-filter-error, menus and seller views used. REQ-30 explicitly excluded by D-12. No live release, remote writes or project changes.

|AC|Promise|Verdict|Observed proof|
|---|---|---|---|
|28.1|Live auctions followed by unnamed red live mark|met|browse pair. H1 accessible name “Live auctions”, trailing SVG aria-hidden, rgb(244,66,35).|
|28.2|Sliders, Filters and five sorts on heading right, Ending soon default|met|At 1280 heading center y531, Filters x920 center y531. Selected each sort at both sizes. First lots for Ending soon, Newest, Most bids, Lowest price, Highest price were Rolex, Noguchi, Porsche, Braun, Porsche.|
|28.3|Show, price bounds, Apply, Clear filters, combined status/category/price, error wording|met|error, combined, Live, Ending-soon, Scheduled, Closed pairs. Cameras $1–2600 left Hasselblad alone. Clear returned to ?category=Cameras. Either bound abc and 3000 above 2600 gave “Enter a lowest price below the highest.” Scheduled 1312, closed lamp and Technics, 12 live. Temporarily setting lot 1308 to 3610 then 3590 seconds left excluded then included it in ending_soon. Restored time.|
|28.4|Panel count excludes chips|met|Cameras alone “Filters”, two bounds “Filters · 2” also after reload, Scheduled alone “Filters · 1”.|
|28.5|All items grid, distinct leading icons, light borderless chips and dark selection|met|browse pair. Eight distinct leading SVGs, first a grid. Selected #171719, other #f5f5f6 with same-colour edge as mockup.|
|28.6|Watches, Cameras, Design, Fashion, Cars, Music, Other in catalog and Sell, legacy moves|met|browse and sell pairs, same seven in order. Ran Alembic 0004 downgrade, supplied ten old names and ran upgrade in a rolled-back transaction. Furniture/Art/Lighting became Design, Audio/Instruments Music, Bicycles Other, Watches/Cameras/Cars/Other unchanged. Same results for draft PUT and corresponding browse GET, Fashion empty.|
|28.7|Closed initially, tools share next line and panel spans content through 740|met|741 controls y458 beside title. 740 title y458 tools y508, panel x40 width660. 390 title y721 tools y771 panel x16 width358. Initially collapsed, error pair shows open state.|
|28.8|36 white circle inset 13, 44 target|met|browse pair. 44×44 button 9px inside image, white 36px round pseudo-element inset 4. Heart prompted sign-in or watched lot 1304, retained on reload.|
|29.1|Red slanted L before Lotline, link named Lotline at all widths|met|visitor, browse and menu. Marketplace header link accessible name Lotline with red #f44223 two-path mark throughout 390, 740, 741, 960, 961, 1200, 1280.|
|29.2|Bold ~28 at 1200 and current underline at bottom rule|met|1200 computed 28px/700. Auctions 2px solid rgb(244, 66, 35) bottom edge y79 on 80px header.|
|29.3|Auctions first, Sell signed in|met|visitor and browse desktop, menu-390. Followed /sell as seller and bidder.|
|29.4|Verify a bid shield in bar and menu|met|browse-1280 and menu-390, leading shield/check SVG in /verify links.|
|29.5|Right-hand slash hint hidden from assistive tech|met|1280 kbd x1050 inside search ending x1087, aria-hidden=true. Accessibility tree only searchbox “Search auctions”.|
|29.6|Slash focuses search outside fields only, ignores modifiers|partly|results pair after / then hasselblad and Enter. Title field kept literal /. Control, Alt and Meta left focus unchanged. Shift exception F2.|
|29.7|961+ fills gap up to 360, through 740 icon opens focused search|met|961 nav ends x613, field x621 width164. 1200 and 1280 width360. 960 and 741 width240. At 740 and 390 icon opened active input type search, search pair.|
|29.8|Initials with down arrow, no photos|met|browse pair, Profile menu Priya Raman rendered PR then chevron path m7 10 5 5 5-5.|
|31.1|Keep paths, methods, statuses, fields, accepted inputs, no new mandatory fields, rolled-back UI works|partly|Historical a2c8045^ schema passed local comparison. Legacy filters and draft writes 200, unpaged watches/My bids returned Priya’s 1304/1254. No prior release tag or remote to exercise a released UI against the whole current server.|
|31.2|Remove only one release after UI retires use|not checked|git tag -l 'release-*' and git remote both empty. No release chronology. Founder to provide local tagged release history with matching frontend snapshots for retirement and rollback checks, or confirm initial release.|
|31.3|Build rejects interface breaks unless reason and same-PR review|partly|F1. Local bin/api-compat exited 1 on removed path, method, 201, DraftOut.old, enum member and new required DraftIn fields. Real invocation failed closed “cannot reach GitHub to fetch release tags, so there is no baseline to compare with.” No hosted review exercised.|
|32.1|Every changed tree waits for stored backup|met|Local release gate below. Guides-only HEAD^ to HEAD printed backups/2026-12-31T00-20-17Z.dump before merge boundary. README and nested changes produced 00-20-18Z.dump. Retrieved both from local private bucket, pg_restore -l gave “3857; 0 66234961 TABLE DATA public listings lotline” for each.|
|32.2|Backup failure stops before merge|met|Same guides change without pg_dump printed “The backup failed: pg_dump is not installed on this computer” then “release: backup failed; pull request not merged”, exit 1 without boundary marker.|
|32.3|Unchanged tree needs no backup or new deployment|met|HEAD against HEAD printed only “reached merge boundary”, exit 0, identical tree, release.deploy=no.|

Executed release lines 4, 10–16 and 146–169 in a local shell with the baseline supplied in place of git describe, real git diff and bin/backup, PostgreSQL 19 container pg_dump via temporary wrapper and local R2. Stopped before gh. Evidence covers configured gate, no production merge or host deployment. For compatibility used shell Git stand-ins for tag discovery and baseline delivery with real bin/api-compat, no commits.

## Access checks

|Action concerning Priya’s data|Signed out|Other seller Theo|Owner Priya|Admin Dana|Suspended owner|Unconfirmed owner|
|---|---|---|---|---|---|---|
|Read session identity and initials|401|own Theo only|200 PR|own Dana only|own allowed|own allowed|
|Read private watch state, unpaged watches and My bids|401|own [], 1291/1308|200 1304, 1254|own [], []|own allowed|own allowed|
|Watch 1304 for Priya|401|own only 204|204|own only 204|own allowed|own allowed|
|Unwatch 1304 for Priya|401|own only 204|allowed|own only 204|own allowed|own allowed|
|Start/resume her Sell draft|401|own blank|200|own blank|403|403|
|Read draft 16|401|404|200 Design|404|403|403|
|Save category in draft 16|401|404|200|404|403|403|

Replayed with each session’s CSRF header. GET and PUT other-account errors draft_not_found. Both other lists went [] → [1304] → [] without removing Priya’s watch. Priya retained Design after foreign Cars writes, then Music after her own writes and both restricted-owner attempts. Temporarily changed and restored local confirmation and suspension timestamps, observed account_suspended and email_not_confirmed. Screen denials in heart, out, theo, admin, suspended and unconfirmed. Owner also saw only her draft on /sell. Public search, filters and sorting use query parameters. Backup and compatibility run outside app roles.

## F1 — Compatibility check passes narrowed inputs

Breaks: REQ-31 AC1 “accepts every value it accepted” and AC3 “A check fails the build when the server's published interface breaks AC1 against that of the last release.”
Chance: normal. A developer changes a string to an enum under AC3.
Proof: seen. Use current api/openapi.json as release-1 with GET /api/lots query show schema replaced by {"type":"string"}. Compare unchanged current file with bin/api-compat. Exact output “api-compat: api/openapi.json keeps everything release-1 published.” exit 0. GET /api/lots?show=pending returned 422 “Input should be 'live', 'ending_soon', 'scheduled' or 'closed'”. Control with pending explicitly in old enum failed exit 1 “removed value "pending" from query value show”. No exception. Separately adding an optional brand parameter or 404 response only to baseline also passed. FastAPI rule 30 names success statuses, so the narrower request alone establishes the finding.
Flow: broken. The build gate can approve a change that rejects old calls. No automatic fallback. No actual released client failure asserted.
Live with it: no (PRD). Maintainers get a false compatibility result before rollback.
When: now
Severity: high
Category: deploy

Already filed: BUG-202. Raised from medium/prd to high/deploy because the mandated CI gate returned a false pass on a schema-visible narrowing in a normal comparison. Reproduced again using an isolated local Git origin with an actual release-1 tree tag, no mocked Git calls or exceptions.

## F2 — Shift plus keypad divide moves focus

Breaks: REQ-29 AC6 “It does nothing inside a field or with a modifier key held.”
Chance: occasional. Keyboard user presses Shift with a key that still produces slash, such as keypad divide.
Proof: seen. Focus Lotline and press Shift+NumpadDivide in Chromium. Recorded [ '/', 'NumpadDivide', true, true, 'search' ] for key, code, shiftKey, isTrusted, active element type. Repeated at 1280 and 390, shift pair. Shift+Slash on US main keyboard produced ? and kept link focus. Control, Alt, Meta did not trigger search.
Flow: works. Search still works, but focus moves unexpectedly.
Live with it: no (PRD). Modified slash invokes the shortcut despite AC6.
When: release
Severity: medium
Category: prd


## Story follow-up and notes

- STR-58. Isolated tree tags in a scratch repository exercised the real fetch. No tags passed, missing schema failed, release-2027-01-05-10 won over -9, and removal of GET /api/lots with a -9 exception failed. A matching -10 line with reason “retired by client” printed “honoured exception” and passed. Reviewer approval is a separate process. To check it and AC2, supply prior release history and corresponding review evidence offline.
- STR-59. Single-file scratch trees web/a, api/alembic/b, file and .dot each returned git diff --quiet exit 1 with the configured glob. With pg_dump working and local storage unavailable, output was “The backup failed: could not store backups/2026-12-31T00-23-05Z.dump” followed by “release: backup failed; pull request not merged”, exit 1.
- STR-67/77. Explicit Show Live plus $100 yielded Filters · 2 before and after Cameras on both widths. Escape closed the dialog. Error screenshots show the bounds message.
- STR-68. Music showed Gibson and Braun. Fashion said “No auctions match. Try fewer words or another category.” with Clear filters. Search Design returned 1291, 1301, 1310, 1302. Draft Food gave 422 “Choose a category.” The copy table preserved the ten old values. A second transactional downgrade restored all ten and mapped new Design/Fashion to Furniture/Other.
- STR-69. Admin account target 64×44 at both widths. Treated the distinct admin navigation as drawn in the trusted admin mockup, including the link “Lotline admin” and no marketplace search. Marketplace logo name was “Lotline”. Dark, music, fashion and adminheader pairs saved. The matrix names Ctrl, Cmd and Alt, all passed. The broader PRD modifier wording is why F2 includes Shift. The accepted shortcut off-switch departure is separate.
- The existing PostgreSQL service was already running. Stopped bin/dev by PID 72245 and verified its entire process tree exited. No app code, tests, commits or remote state changed.
