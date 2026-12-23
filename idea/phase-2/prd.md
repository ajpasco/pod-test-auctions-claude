# PRD increment: what the originals asked for

This adds to `docs/prd.md` of Lotline. It comes from a line-by-line check of the founder's originals (`idea/prd.md`, `idea/tech-spec.md`, `idea/mockup-spec.md`, `idea/lotline-1268.json` and the home page picture `.pod/demo/mockup-compare/original.jpg`) against the kit's documents and code. Revised on 2026-12-23 after the outside review; `coverage.md` lists every claim, its class, its evidence and how each review finding was ruled.

The IDs in brackets point to rows of `coverage.md`: **P** is a line of `idea/prd.md`, **T** of `idea/tech-spec.md`, **M** of `idea/mockup-spec.md`, **J** of `idea/lotline-1268.json`, and **O** an element of the picture. A letter after the number picks one claim on that line.

## Founder's words

None yet. Nothing here is agreed until the founder answers "Founder decisions needed" at the end.

## How to read this

- **Requirement** criteria come from an original line or the picture, cited in brackets. They are built as written unless the decision named under the requirement says otherwise.
- **Proposal** criteria are details the originals do not state. Each is marked "Proposal" and names its decision (D-n). It is built only if the founder accepts it in words.
- A requirement marked **defect fix** restores something the kit's own PRD already requires. It needs no decision.
- Where the founder keeps the kit's version of a changed claim, that requirement or criterion is dropped, and the departure is recorded in `docs/prd.md` under "Founder's words", in his words.

## Summary

The kit carried most of the founder's originals. Of 606 claims, 321 are built and working and 106 are owned by planned stories. 47 are departures the founder agreed to. 73 are built but not working: 59 already have an open bug, and 14 have none yet. The rest are 13 claims nothing carries and 46 the kit changed without the founder's words.

This increment covers those 59, plus the 14 defects with no bug yet:

- REQ-18 to REQ-33 are the work to build.
- G-1 to G-10 are defects for pod-works to file as bugs. REQ-21, REQ-22, REQ-24 and REQ-27 AC1 fix the other unfiled ones.
- C-1 to C-3 are criteria that three planned stories are missing.
- D-1 to D-24 are the founder's decisions, including the claims that need no building.

The ones that matter most to bidders:

- a way to report a refused bid
- live prices on every page
- a receipt that tells a tied bidder the truth
- an outbid bidder seeing their own maximum
- notices that are not missed
- fingerprints the founder's own sample can be checked against

Requirements continue from REQ-17. Journeys keep the numbers of `docs/prd.md`.

## Journeys changed by this increment

**JRN-3 · Bid (core flow)**

- Step 3 adds: "If the bid is refused, the bidder sees why and can report it to support." (P-223b)
- Step 5 adds: "The bell in the header shows a red dot for a notice not yet seen, and the notice opens the lot." (O-7, M-19e)

**JRN-6 · Verify a bid or an auction**

- Step 1 adds: "Or select a closed auction from the list under **Verify a bid**." (M-71b)
- Step 3 adds: "Each bid in the saved file carries its receipt code." (J-16)

**JRN-9 · Follow lots** and **JRN-12 · Profile and settings**

- Every lot shown on Watchlist, My bids, My listings and a profile updates live, 24 to a page. (P-155a)

## Requirements

### REQ-18 · Report a refused bid (JRN-3, JRN-4)

- AC1: Every screen that shows the API refusing a sent bid offers a way to report it to support. That covers each refusal the bid endpoint returns:
  - the auction has ended
  - the auction was cancelled
  - bidding has not opened
  - the bidder's own listing
  - bidding too fast
  - the price has moved past the maximum
  - the $1,000,000 limit reached, or the maximum already at it
  - an unconfirmed email, or a suspended account (the endpoint's own checks, `api/app/routers/bids.py:32-35`)

  (P-223b)
- AC2: The support address is the founder's `SUPPORT_EMAIL`. It is shown as text, so a bidder without an email app can copy it. (T-80b)
- AC3: "That didn't go through. Try again." is not a refusal, because the bid may have been taken, so it offers no report. Panels shown instead of the bid form send no bid, so they are not refusals either: confirm your email, a suspended account, your own listing, the limit already reached. (P-223b)
- AC4, **Proposal (D-23)**: the way to report is a **Report a problem** link that opens the bidder's email app. The subject is "Refused bid on lot {lot number}". The body gives the lot number and title, the time of the refusal and the message the app showed. It leaves out the maximum, because no one may see a maximum before the close (P-239); the bidder can add it.

### REQ-19 · Fingerprints as the founder defined them (JRN-6)

Depends on D-1. Written for the recommended option B.

- AC1: Each log entry's fingerprint is SHA-256 of the previous entry's fingerprint, as 64 lowercase hex characters, followed directly by the canonical JSON of the entry's body (sorted keys, no spaces). The first entry's previous fingerprint is 64 zeros. (T-212a)
- AC2: The body is `{lot, seq, kind, data}`, so every entry names its lot, as every record of the founder's sample does. A log whose entries name a different lot from its file fails "entries unbroken and in order". This adds to BUG-181's fix, which compares a result with the lot shown; it does not replace it. (T-212a, J-3)
- AC3: The founder's sample is a test vector. A test-only reader rebuilds each sample record's body, `{bidder, lot, seal, seq, time}`, and reproduces all 19 `hash` and `code` values in pytest and in Node. The app's verifier reads Lotline's own files. It reads the sample's shape only under option A of D-1. (T-212a, J-15, J-16)
- AC4: Receipt codes keep their form: bid number, hyphen, first 12 characters of the fingerprint. (T-212d)
- AC5: One formula everywhere: the API's writer, both checkers, the failed-check marking, `bin/tamper`, the shared vectors and the separate verifier (STR-35). It ships before STR-35 and STR-37. (T-212a)
- AC6: Before it ships, an inventory shows that no environment except development holds a bid log or a published fingerprint. If one does, the work stops and the founder is asked. Development and sample data are rebuilt. (T-212a)

### REQ-20 · The saved bid log carries what the sample carries (JRN-6)

The sample's values are not reproduced (KS:417, agreed), only its fields. Depends on D-2.

- AC1: Each bid entry carries its receipt code as `code`, such as `1-4b19e7e99b7c`. (J-16)
- AC2: The top level carries `start` and `price`, in the units D-2 chooses. (J-5, J-8a)
  - `start` is the lot's starting price, in every status. Where the log has an opened entry, the verifier checks that the two agree.
  - `price` is the public price shown on the lot at the moment of saving: the current price while live, the final price once sold. It is empty while scheduled, unsold or cancelled, as the closed entry already is for an unsold lot.
- AC3: The verifier fails a file whose `code` does not match its entry's bid number and fingerprint, naming the entry, and one whose closed `price` differs from the result. (J-16, J-8a)
- AC4: `step`, `closed`, the units and the list's shape follow D-2. (J-6, J-7, J-9, J-12)
- AC5: The file is read from one database snapshot, so its status, price and entries agree (BUG-184).

### REQ-21 · Live prices on every page (JRN-9, JRN-12) · defect fix

The kit's REQ-5 AC1 (KP:437) already requires this.

- AC1: On a profile, each listing's price, bid count, status and time left update within 1 second. The listings show 24 to a page, with next and previous pages. (P-155a)
- AC2: On Watchlist, My bids and My listings, every lot shown updates within 1 second, 24 to a page, with next and previous pages. (P-155a, P-162)
- AC3: For one release, the API still answers Watchlist and My bids without a page with every lot, as now, so a front end rolled back by one release keeps working (REQ-31). (P-155a, T-226c)
- AC4: The receipt and the refusal screens follow the lot live, like the lot itself. If the connection drops, they mark the price as last known (REQ-5 AC2). They never show a price as current that is not. (P-156b)
- AC5, **Proposal (D-20f)**: a bidder with more than 100 live lots gets live standing and outbid notices for the 100 ending soonest, a cap the spec states.

### REQ-22 · The receipt tells a tied bidder the truth (JRN-3) · defect fix

The kit's REQ-3 promises a receipt "even if another bidder is still ahead" (KP:422).

- AC1: When a bid is accepted but another bidder still leads, the receipt says "Bid accepted. Another bidder is still ahead." It no longer says "Another bidder's maximum is higher.", which is false when the maximums tie and the earlier bid leads. (M-29a, M-33b)
- AC2: Worked example: lot 1308 at $128,500 with a $500 increment. Bidder A's maximum is $129,000. Bidder B then enters $129,000. B's receipt says "Another bidder is still ahead." The price is $129,000. (M-33b)

### REQ-23 · The bell (JRN-3, JRN-5, JRN-9)

- AC1: For a signed-in user, the header shows a bell button named "Notifications", between search and the account button. (O-7)
- AC2: A red dot on the bell shows that there is a notice the user has not seen. The dot is never the only sign: the button's name then reads "Notifications, new". (O-7, REQ-14 AC7)
- AC3: Selecting the bell opens a list of notices. Selecting a notice opens the affected lot. (M-19e, O-7)
- AC4, **Proposal (D-5)**: everything else about the bell is a proposal, listed under D-5: which events, how many, when a notice counts as seen, the empty text, email settings, visitors and how a new notice arrives.

### REQ-24 · Bid history in the lot (JRN-3) · defect fix

The kit's REQ-14 AC4 (KP:524) already lists it.

- AC1: The lot dialog's right column shows the bid history after the countdown and before the increment and bid form, the order M-23 gives. It lists the four newest bids, each with bid number, bidder, "Sealed" or the revealed maximum, receipt code and time. Only bids are listed. (M-23d)
- AC2: **Show earlier bids** loads four more. **View bid log** opens the full log, where **Save log** is. (M-23d, KP REQ-10 AC14)
- AC3: A new bid appears at the top within 1 second. At the close, the list shows the revealed maximums. (M-23d, P-155a, P-190b)
- AC4: The order is the same at every width. On a phone the history sits inside the stacked bidding details, before the bid form. (M-23e, M-58)
- AC5: A lot with no bids shows "No bids yet." (M-23d)
- AC6: The dialog stays within 90% of the visible height and scrolls inside. (M-65c)

### REQ-25 · Verify a bid lists closed auctions (JRN-6)

Depends on D-7. Builds on STR-36, which adds the page.

- AC1: Below the receipt code field and the saved receipts, **Verify a bid** lists closed auctions, most recently closed first, 24 to a page. Each shows the photo, title, lot number, final price or "Unsold", and when it closed. (M-71b)
- AC2: Selecting one opens that auction's Verify result on this page, which runs the checks. (M-71b)
- AC3: Worked example: under **Verify a bid**, selecting the Technics SL-1200 MK2 shows nine matching bids, a $790 winning maximum, a $770 runner-up and a $780 price. (M-71a, M-71b)
- AC4, **Proposal (D-7)**: cancelled auctions are left out, because they have no result to verify. STR-37 leaves them out the same way.

### REQ-26 · Time left with seconds under a day (all journeys)

Depends on D-8.

- AC1: Time left reads like 2d 4h for a day or more, 02h 25m 37s under a day, 12m 30s under an hour and 45s under a minute. This replaces KP:517's "3h 20m". (O-12, P-210c)
- AC2: Every countdown under a day visibly changes each second. That covers cards, the banner, the lot, the bid review, the receipt, Watchlist, My bids and My listings. (M-15d)
- AC3: Countdowns keep fixed-width digits and stay on one line at 390 pixels, so the text neither shifts nor wraps as it ticks. (M-63a)

### REQ-27 · The featured banner as the founder drew it (JRN-3)

AC1 is a defect fix (KP:523). AC5 depends on D-13 and the rest on D-9.

- AC1, defect fix: from 671 pixels up, the photo fills the whole banner. Its left side darkens under the copy, and the subject stays clear on the right. The copy is the title, current bid, countdown, **View auction** and the heart. (M-13b, M-56b, O-9)
- AC2: Above the title, a label reads "FEATURED AUCTION", in small capitals, after a red dot. (O-10)
- AC3: The current bid and the time left are larger than their labels, about 22 pixels at 1,200, with a thin vertical line between them. (O-11b, O-11c)
- AC4: Three dots, centred near the bottom of the banner, show which featured auction is showing; the current one is longer. Screen readers hear "1 of 3". (O-15)
- AC5: The heart is an outlined circle on the photo. It fills red when watched, as on cards. (O-14)
- AC6: At 1,200 pixels wide the banner is about 350 pixels tall, so the top of the first row of cards shows in a window 750 pixels high. (O-17)
- AC7: At 670 pixels and below the layout stays as now: the photo above the copy on dark (M-59). The label and the dots show there too, the dots still centred. (O-10, O-15)
- AC8: The previous and next buttons are translucent dark circles with a fine light outline and white arrows, at the lower right. (O-16b)
- AC9: The height in AC6 is a minimum, not a fixed size. A long title wraps and the banner grows, and the banner's error message is never cut off (the kit's STR-38 history, KP:236-238). (O-17)
- AC10, **Proposal (D-9)**: with two featured auctions there are two dots. With one there are no dots and no previous or next buttons.

### REQ-28 · Catalog heading, filters and categories (JRN-3)

AC1 is a missing claim and needs no decision. The rest depend on D-10.

- AC1: The "Live auctions" heading has a red live icon after it. The icon is decorative and has no name. (O-18)
- AC2: On the heading's line, at the right, sit a **Filters** button with a sliders icon and a sort menu. The menu reads "Ending soon" by default and holds the five sorts of REQ-6 AC3. (O-19)
- AC3: **Filters** opens a panel holding **Show** (status), lowest price and highest price, with **Apply** and **Clear filters**. The rules and messages of REQ-6 AC2 apply. (O-19)
- AC4, **Proposal (D-10)**: while a filter in the panel is set, the button shows how many, such as "Filters · 1". The category chips are not counted, because they stay in view. The picture does not show this state.
- AC5: The category row starts with "All items" and a grid icon. Each category has its own icon before its name. Unselected chips are light grey with no border, and the selected one is dark. (O-20a, O-20b)
- AC6: The categories are those the founder chooses under D-10. The Sell form's category list is the same list. (O-21)
- AC7: Filters are closed when the page opens. At 740 pixels and below, **Filters** and the sort menu sit on one line under the heading, and the panel opens full width. (O-17, O-19, M-58)
- AC8: A card's heart shows as a white circle about 36 pixels across, about 13 pixels in from the photo's corner. Its touch target stays 44 pixels (REQ-14 AC7). (O-22b)

### REQ-29 · The header as the founder drew it (all journeys)

AC1, AC4 and AC5 are missing claims. The rest depend on D-11.

- AC1: The logo is a red slanted "L" mark followed by "Lotline", at every width. The link's name stays "Lotline". (O-1a)
- AC2: "Lotline" is large and bold, about 28 pixels at 1,200. The current page's red underline sits on the header's bottom rule. (O-1b, O-3b)
- AC3: The first navigation item reads "Auctions". **Sell** stays in the navigation for signed-in users (P-72). (O-3a)
- AC4: **Verify a bid** has a shield icon before its name, in the header and the menu, once STR-36 shows it. (O-5b)
- AC5: The search field shows a "/" hint at its right. The hint is hidden from screen readers. (O-6b)
- AC6, **Proposal (D-11)**: pressing "/" outside a text field puts the cursor in search. The picture shows the hint, not what it does.
- AC7: From 961 pixels, the search field fills the space between the navigation and the icons, up to 360 pixels. At 740 and below, the search icon opens the field with the cursor in it. (O-6c, M-58)
- AC8: The account button shows a down arrow after the avatar. (O-8)

### REQ-30 · Text on the View auction button

Depends on D-12. The recommendation is to drop this.

- AC1: **View auction** on `#F44223` uses white text, as in the picture. (O-13)

### REQ-31 · Endpoints stay compatible for one release (all journeys)

- AC1: A release's API keeps every endpoint, method, response status and response field of the previous release, accepts every value it accepted, and requires no new request field. A front end rolled back by one release keeps working. (T-226c)
- AC2: An endpoint, field or value is removed only in the release after the front end stops using it. (T-226c, T-223a1)
- AC3: A check fails the build when the API's schema breaks AC1 against the schema of the last release. A deliberate break needs a written reason and a reviewer's approval in the same pull request. (T-226c, T-238)

### REQ-32 · A backup before every release (production)

Depends on D-14.

- AC1: `./release` takes a backup before every release that changes any file, not only those that change the database, and waits until the backup is stored. (T-223d)
- AC2: If the backup fails, the release stops before merging. (T-223d)
- AC3: A release with no changed file deploys nothing new and needs no backup. (T-223d)

### REQ-33 · Sessions record the device (JRN-8)

Depends on D-15. The recommendation is not to build it.

- AC1: Each session records the device it was signed in from, as browser and system, such as "Firefox on macOS", at sign-in and at sign-up. (T-184b)
- AC2: The label is never shown to anyone else and is deleted with the session. The raw browser string is not stored. (T-184b, P-257c)

## Defects to file

Found by this check, with no BUG file yet. Each breaks a claim the kit already carries. pod-works files them as bugs; no founder decision is needed, except G-3's words.

| # | Claim | Defect | Evidence | Fix, as a test can check it |
| --- | --- | --- | --- | --- |
| G-1 | M-3a | An outbid bidder's lot does not show their maximum | `web/components/bid-form/bid-form.tsx:126-127` shows it only while leading; `api/app/listings/lot_view.py:152-155` sends it for any bidder; KP:617 (agreed) | A bidder with a maximum on a live lot always sees "Your maximum is $X", leading or outbid |
| G-2 | M-27d | The out-of-range message names a different range from the one checked | `bid-form.tsx:68-70` checks `minimum_cents` and names `suggested_cents`; BUG-106 | The message states the range the check accepts |
| G-3 | P-140b | The leader's warning says "is holding the price down" when it may not be | `web/components/bid-review/bid-review.tsx:63-67`; the founder approved the trigger and cap (KP:202-216), not these words | The warning says only "Raising your maximum may move the price up by as much as $X." The founder confirms the words |
| G-4 | M-23c | "Bids rise by" is not updated live, so it is wrong once the price crosses a band | `web/lib/live.ts:91-97` keeps the page's increment; `lot-dialog.tsx:105-106` | The live message carries the increment; a bid from $995 to $1,000 changes "Bids rise by $5" to "$25" within 1 second |
| G-5 | M-19e | A lead that lasts less than one live update gets no outbid notice | `web/components/live-provider/live-provider.tsx:139-150` needs an observed lead; `bid-form.tsx:84-89` does not record the receipt's; the hub sends one state per 200 ms (`api/app/live/hub.py:127-145`) | A receipt saying leading counts as the lead; outbid within 100 ms of it, the notice still shows |
| G-6 | P-168a | A watch or first bid in a lot's last minute gets no ending-soon email | The founder kept the email for the last hour (KP:224-226); the sweep runs once a minute (`api/app/tasks.py:162-175`, `api/app/notify/due.py:37-80`); BUG-140 asks for a test only | Watching or bidding on a lot that ends within the hour adds the row at once; a watch 30 seconds before the end sends one email |
| G-7 | P-7f, P-191b, P-217b | The checks do not catch bid times going backwards or a bid before the opening | `api/app/log/checks.py:194-230`, `web/lib/verify/checks.ts:182-215`; adds to BUG-186 | Both fail such logs and name the entry; cases in `tests/vectors/` |
| G-8 | M-46a | A closed result shows the top two maximums and one line for all seals, not each maximum with its own check | `web/components/verify-result/verify-result.tsx:129-191`; KP:491 | The result lists each revealed maximum with pass or fail for its seal |
| G-9 | P-257c2, T-222b2 | Front-end server logs carry no user ID, and pass through any printed text | `web/instrumentation.ts:14-20`, `web/lib/log.ts:9-12` | Signed-in requests log the user ID. **Proposal (D-20g)**: text shaped like an email address is replaced with "[email]" |
| G-10 | T-342a | `bin/live-check` accepts a redirect as healthy | `bin/live-check:9-16` uses `curl -fsS`, which passes a 3xx | Each `/healthz` must answer exactly 200 |

## Corrections to planned stories

Criteria these stories need before they are built. Each comes from an original line.

- **C-1, STR-36 (M-3c).** For a closed auction, the receipt check also says whether that bid won: "This bid won at $780." or "This bid did not win. Bidder 4 won at $780." STR-36 marks the entry but says neither.
- **C-2, STR-37 (T-209b, P-218c).** Closing defers the publishing task once its transaction commits, so `api/app/auctions/closing.py` joins the story's files, with a test that a close queues it. **Proposal (D-23)**: the result shows its final fingerprint beside **Compare with the public copy** and says the copy's must be the same.
- **C-3, STR-51 (P-243b, T-183b, T-188b).** After a deletion, no row links any of the person's bidder numbers to their account, directly or through orders, ratings or notifications. Orders keep their amounts. STR-51's test that searches every table extends to these joins.

Two kit corrections found on the way (outside review A17):

- KM:638, the seller's payment email, says "You can now rate them". Sellers no longer rate buyers (KP:186-190).
- KM:618 shows rating writers' names to admins. The founder's rule against naming writers (KP:158-172) was about public profiles, so this needs his word (D-24).

## Out of scope

- Anything not in the originals: push or text messages, account photos, a list of signed-in devices, notification settings beyond REQ-7's.
- The open bugs this check classed (see `coverage.md`). They are fixed through their own records.
- Planned stories, except where C-1 to C-3 add criteria.
- How the proof is run and published. Allan's definition of the proof replaces the original's instructions (P-292, P-293, P-305), and D-16, D-18 and D-19 put the rest to the founder.

## Founder decisions needed

One line each: the original, the kit now, the choice, and a recommendation. The founder decides. Nothing here is decided. D-3, D-4 and D-6 are withdrawn: the kit's own PRD already requires the original, so REQ-21, REQ-22 and REQ-24 are defect fixes.

| # | Claim | Original | Kit now | Choose | Recommendation |
| --- | --- | --- | --- | --- | --- |
| D-1 | T-212a (REQ-19) | Fingerprint = SHA-256 of the previous fingerprint followed by the record's canonical JSON. The sample reproduces 19 of 19, with the lot in every record | One JSON object with the previous fingerprint inside it, no lot (KS:340) | **A**: the original formula and the sample's file shape, so the app's verifier reads the sample. The originals define no records for openings, extensions and closes, so the founder would have to approve those. **B**: the original formula over the kit's entries, with the lot in every body; the sample is a test vector only. **C**: keep the kit's formula, recorded as a departure | **B**, now. Nothing is published yet, so the change is cheap; after STR-37 publishes it never will be. It is the founder's written formula and ties each entry to its lot. A needs record shapes the originals never give |
| D-2 | J-5 to J-16 (REQ-20) | `demo`, `lot`, `title`, `start`, `step`, `closed`, `price`, then `bids` with `bidder`, `seq` (the bid number), `time`, `seal`, `hash`, `code`. Money in whole dollars | `lot`, `title`, `status`, `saved_at`, `winner`, `price` (sold only), then `entries` with `seq` (every entry), `kind`, `data`, `previous`, `hash`. Money in cents | Per field: add `code`, `start` and a current `price`; add `step`; `closed` true/false or the status word; whole dollars or cents; one `entries` list or the sample's `bids` | **Add `code`, `start` and the current `price`** (REQ-20). **Keep cents**: the original tech spec stores money in cents (T-179), and whole dollars lose the cents a price can have. **Keep the status word**: it says sold, unsold or cancelled, which a Boolean cannot. **Leave out `step`**: the agreed table sets the increment by price, so one lot has several. **Keep one `entries` list** in log order: the original PRD puts openings, extensions and closes in the same chained log (P-188). `demo` is demo-only |
| D-5 | O-7 (REQ-23) | A bell with a red dot. A notification opens the affected lot (M-19) | No bell. The outbid notice goes once closed | Each proposal below: accept, change or drop | **Accept them all.** The list is every auction event the app emails about (KP:458): outbid, ending within the hour, won, lost, sold, unsold, order unpaid, then payment received and listing removed once STR-44 and STR-48 add them. It shows whatever the email settings, because they turn off email, not events. It keeps the 20 newest. A notice counts as seen once the panel that showed it is opened. With none, it reads "No notices yet." Visitors see no bell. A bidder's notices arrive over the live connection within a second. Others (seller, watcher, payment) arrive within a minute, or at once when the tab regains focus |
| D-7 | M-71b (REQ-25) | Under Verify a bid, select a closed auction | A code or a saved receipt only | Keep, or change; and whether cancelled auctions are listed | **Change**, inside STR-36. **Leave cancelled auctions out**, as STR-37 does |
| D-8 | O-12, M-15d (REQ-26) | 02h 25m 37s; the clock updates every second | 3h 20m under a day (KP:517), so it visibly changes once a minute | Keep, or change. "Under a day" is this check's reading of where seconds start: the picture shows one time, and the PRD gives no form between an hour and a day | **Change**, with seconds under a day. A clock that seems still for a minute reads as broken |
| D-9 | O-10 to O-17 (REQ-27) | Label, larger numbers with a divider, dots, translucent buttons, about 350 pixels tall | None of these; at least 440 pixels tall | Keep, or change each | **Change** all of them. AC1 needs no decision: KP:523 already says so |
| D-10 | O-19 to O-22 (REQ-28) | Filters button and sort menu on the heading line; grey chips with icons, "All items"; Watches, Cameras, Design, Fashion, Cars, Music; smaller hearts | Four fields always open; outlined text chips, "All"; ten categories (KP:633, a kit choice); 44-pixel hearts | Keep or change: the controls, the chips, the hearts, the list. If the list changes, where each old category goes | **Change the controls, chips and hearts.** **Use the picture's six categories**: its chip row ends with room to spare, so it reads as the whole list. Proposed mapping: Furniture, Lighting and Art to Design; Audio and Instruments to Music; Bicycles and Other to a seventh, "Other", since the picture has no home for them. Fashion starts empty. The founder may prefer to keep Bicycles |
| D-11 | O-1b, O-3, O-6, O-8 (REQ-29) | Large wordmark; "Auctions" underlined on the rule; wide search with "/"; a photo with an arrow | 17-pixel wordmark; "Live auctions"; 220-pixel search; initials, no arrow | Keep or change each; and whether "/" focuses search | **Change** all but the photo, and **accept "/"**. **Keep initials**: a photo means adding photo uploads to accounts, which no original asks for |
| D-12 | O-13 (REQ-30) | White text on the red View auction button | Dark text on every red button, because white on `#F44223` is 3.7:1 and the PRD asks for 4.5:1 (KP:650, REQ-14 AC7) | Keep, or change. The picture shows only View auction; changing it alone would make it unlike every other red button | **Keep the kit's dark text** on all of them, recorded. White fails the contrast the founder's own PRD sets |
| D-13 | O-14 (REQ-27 AC5) | Outlined heart on the banner | White filled circle | Keep, or change | **Change**, with REQ-27 |
| D-14 | T-223d (REQ-32) | `./release` backs up before each release, with `release.migrations` set to the migration files (T-333) | Backs up only when a release changes `api/alembic/` | Keep, or change. The original's own key would also back up only on migration changes; its words say every release | **Change** to every release that changes a file. A bad release can damage data without a migration, and a backup costs minutes |
| D-15 | T-184b (REQ-33) | Sessions hold the device | No device | Build it, or record it as not needed | **Record it as not needed.** Nothing in the originals uses it, and it adds personal data the privacy table (P-234 to P-241) does not list |
| D-16 | P-9d, P-31b2, P-32, P-38, P-262b | Every claim has a published test; the scorecard, cost and pull requests published; test scripts and results published with failures included; a live event | The app writes proof scripts and results to `proof/results/` (STR-53 to STR-57); publishing them, and the live event, are the founder's work (KP:576) | Where results are published and by whom; whether failures are included | **Keep it the founder's work**, recorded in his words, and publish `proof/results/` as written, failures included. Allan's definition of the proof (2026-12-23) already says problems are shared publicly |
| D-17 | O-23 | Sample lots as photographs: a watch, a watched Leica, sneakers, an Eames chair | Drawings; no sneakers or Fashion lot | Keep, or supply photos and lots | **Keep the drawings** unless the founder supplies photos the app may use. Whose the pictured photographs are is unknown |
| D-18 | P-36b, P-37b, P-245c, P-258 | No failed proof tests at launch; every closed auction verifies; staging and production apart; 99.5% uptime | Proof tests are planned, but nothing gates a launch; checks run on the newest auction and monthly; deployment and uptime are the founder's (KP:7, KP:600) | A launch checklist the founder signs, and whether the app adds one command that verifies every closed auction | **A founder-signed launch checklist** with these four items, plus **one command** (the separate verifier run over every closed auction's saved log, from STR-35), run once before launch |
| D-19 | P-271, P-272, P-274 | Probe another user's listings, orders, email and settings; 1,000 watchers and 50 bids a second in the last minute; restore last night's backup and verify every auction log | STR-54 expects reads of public listings refused; STR-55 leaves the window and workload open; STR-56 takes the latest backup and checks closed auctions only | a) the load test's window and workload; b) what a probe tries; c) the backup's age and the states checked | a) **The last 60 seconds of one auction**, counting accepted bids and refusals separately, with 95% of accepted bids answered within 500 ms. b) **Drafts, unpublished photos, orders, email, settings and every change**; public listings stay readable. c) **The newest nightly backup**, at most 24 hours old, with every log verified: live and scheduled lots' chains as well as closed results |
| D-20 | P-123c, P-68b, P-130i, P-150b2, P-210b2, REQ-21 AC5, G-9 | a) at least 12 characters; b) land signed in; c) the listing fields have no location; d) closes within 1 second even across a restart; e) times in the viewer's zone; f) every open page updates; g) logs hold no personal data | a) also at most 128, and the message gives only the minimum; b) another browser asks for a sign-in; c) a required city and state; d) closes as soon as the app is back; e) emails in New York time; f) live standing for 100 own lots at most; g) printed text passes through | Keep each as a recorded departure, or change | **Keep all seven**, recorded, and add "12 to 128 characters" to the message in (a). a) An upper limit protects the server from long hashes. b) A link opened on another device should not sign that device in. c) The mockup shows and searches a location, so it must come from somewhere. d) A server that is down cannot close on time. e) An account has no time zone. f) The cap protects a busy close. g) Masking email-shaped text is a cheap guard |
| D-21 | T-146-160c, T-171, T-199, T-214, T-240, T-288, T-303 | main.py does nothing else; the router checks the rate; one rate row per minute; a CSRF token on every change; the seed makes sample auctions; no bare except; one client file | Error handlers in main.py; the rate check inside `place`; one row per key with a window; Origin-only checks for signed-out calls; sample data in `bin/sample-data`; a worker catch-all and suppression comments; a client folder | Keep each, recorded in `docs/spec.md`, or change | **Keep all**, recorded. None changes what a user sees, and each has a stated reason in the kit's rules or spec |
| D-22 | P-189b | Names and emails never appear in the log; a removal appears in the public log (P-108) | STR-48 will publish the admin's free-text reason (KP:503) | Publish the reason, or keep it in the admin log only | **Admin log only.** The public entry says "Removed by an admin". Free text can carry a name, and the original asks only that the removal appears |
| D-23 | REQ-18 AC4, C-2 | The bidder can report a refused bid; a mismatched outside copy shows the log changed | Neither | Accept, change or drop the two proposals | **Accept both.** Leaving the maximum out of the report keeps P-239 |
| D-24 | A17 | Rating comments name no writer (the founder, for public profiles) | Admins see writers' names (KM:618) | Whether admins see who wrote a rating | **Yes for admins**, recorded. An admin removing an abusive rating needs to know whose it is |
