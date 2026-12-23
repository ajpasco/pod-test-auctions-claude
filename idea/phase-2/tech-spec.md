# Tech spec increment: what the originals asked for

This adds to `docs/spec.md` for the increment in `prd.md`: REQ-18 to REQ-33, the defects G-1 to G-10 and the story corrections C-1 to C-3. It was revised on 2026-12-23 after the outside review. The tier, stack, host line and `Full tests on:` line stay as they are.

Nothing new runs here: no service, no job queue and no dependency. Every change reuses a table, endpoint or component the app already has.

A part that depends on a founder decision (D-n in `prd.md`) is built only as that decision says. Where the founder keeps the kit's version, the part is skipped and `docs/spec.md` records the departure. Parts marked **Proposal** follow a proposal in `prd.md` and wait for the same decision.

Rule numbers are the kit's own: RF is `rules/fastapi.md`, RN is `rules/nextjs.md`.

## What changes, by item

| Item | API | Front end | Data and tools |
| --- | --- | --- | --- |
| REQ-18 Report a refused bid | Bid refusals carry `support_email` (`app/main.py` handlers, `app/schemas/errors.py`) | `components/report-refusal/`, used by `bid-refused/` and the review's refusal message | none |
| REQ-19 Fingerprints | `app/log/fingerprints.py`, `app/log/entries.py`, `app/log/checks.py`, `app/log/public_log.py` | `lib/verify/fingerprints.ts`, `lib/verify/checks.ts`, `components/verify-result/faults.ts` | `bin/tamper`, `tests/vectors/`, new `bin/log-inventory` |
| REQ-20 Saved log fields | `app/log/public_log.py`, `app/schemas/bid_logs.py` | `lib/verify/types.ts`, `lib/verify/checks.ts` | none |
| REQ-21 Live prices | `routers/watches.py`, `routers/my_bids.py`, `routers/my_listings.py`, `routers/profiles.py` gain `page`; profiles add `ends_at` | `components/profile/`, Watchlist, My bids, My listings use `components/pager/` and `lib/live.ts`; `bid-receipt/`, `bid-refused/` follow the lot | none |
| REQ-22 Receipt wording | none | `components/bid-receipt/bid-receipt.tsx:41` | none |
| REQ-23 Bell | new `app/notify/notices.py`, `routers/notices.py`; the live hub tells a signed-in page about a new notice | new `components/notice-bell/` in `components/site-header/` | `users.notices_seen_id`; one index on `notifications` |
| REQ-24 Bid history | `GET /api/auctions/{id}/log` gains `only=bids` | `components/lot-dialog/` reuses `components/bid-log/` | none |
| REQ-25 Verify a bid list | `app/listings/browse.py`, `app/schemas/lots.py` add the sort and `closed_at` | the Verify a bid page from STR-36 reuses `components/verify-result/` | none |
| REQ-26 Time left | none | `lib/format.ts` `formatTimeLeft` | none |
| REQ-27 Banner | `app/listings/featured.py` asks for a wider photo copy | `components/featured-banner/` | none |
| REQ-28 Catalog | category list in `app/schemas/listings.py` (D-10) | `components/catalog-controls/`, `components/catalog/`, `components/lot-card/`, `components/listing-form/`, `components/icon/` | category revision (D-10) |
| REQ-29 Header | none | `components/site-header/`, `components/search-box/`, `components/site-menu/`, `lib/features/` | none |
| REQ-30 Button text | none | `styles/tokens.css` `--on-brand`, only if D-12 changes it | none |
| REQ-31 Compatibility | none | none | new `bin/api-compat`, run by `checks/types`; `.github/workflows/pod.yml` fetches tags |
| REQ-32 Backup | none | none | `release.config` |
| REQ-33 Session device | `app/accounts/sessions.py` and both callers, only if D-15 builds it | none | `sessions.device` |
| G-1, G-2, G-3, G-5 | none | `bid-form/`, `bid-review/`, `live-provider/` | none |
| G-4 | the live message carries `increment_cents` (`app/live/state.py`) | `lib/live.ts` `withLive` | none |
| G-6 | `app/listings/watches.py`, `app/auctions/bidding.py` add the ending-soon row | none | none |
| G-7, G-8 | `app/log/checks.py` | `lib/verify/checks.ts`, `components/verify-result/` | `tests/vectors/` |
| G-9 | none | `web/instrumentation.ts`, `web/lib/log.ts` | none |
| G-10 | none | none | `bin/live-check` |
| C-1, C-2, C-3 | STR-36, STR-37 (`app/auctions/closing.py`), STR-51 | as those stories | as those stories |

## Data model

| Table | Change | Key rules |
| --- | --- | --- |
| users | Add `notices_seen_id bigint NULL` | The ID of the newest notice the user's bell panel has shown. Null means none seen. Cleared with the other personal fields when an account is deleted (STR-51) |
| notifications | Add index `(user_id, id DESC)` where `user_id IS NOT NULL` | Serves the bell's newest 20 and whether any is newer than `notices_seen_id`. Rows already exist for every event, even when that email is off (`skipped_at`), so the bell needs no new rows |
| listings | Category values mapped to the founder's list, only if D-10 changes it | See Migrations |
| listing\_category\_before | New, only with the category revision: `listing_id`, `category` | Each listing's old category, so the downgrade can restore it. Dropped two releases later |
| sessions | Add `device text NULL`, only if D-15 builds REQ-33 | At most 60 characters, such as "Firefox on macOS". Deleted with the session |

Nothing changes in `log_entries`, `bid_seals`, `auctions` or `bids`. REQ-19 changes how the `fingerprint` column is worked out, not the column.

## Endpoints

| Method and path | Who | Change |
| --- | --- | --- |
| `GET /api/notices` | Signed in (`current_user`) | New. Returns `{has_new, notices: [{id, kind, lot_number, title, at}]}`: the 20 newest auction notices, newest first. `has_new` is true when any row is newer than `notices_seen_id` |
| `POST /api/notices/seen` | Signed in, CSRF | New. Body `{through_id}`, the newest notice ID the panel showed. Sets `notices_seen_id` to the larger of the stored value and `through_id`, and never past the user's own newest row. Answers 204. Safe to repeat |
| `GET /api/watches`, `GET /api/my-bids` | Signed in | Add `page` (from 1), 24 lots a page, and `total`. Without `page` they answer as now, with every lot, for one release (REQ-31); the new front end always sends `page` |
| `GET /api/my-listings`, `GET /api/profiles/{id}` | Signed in; anyone | Add `page` and `total` in the same way; profile listings add `ends_at`. Without `page`, the old answer for one release |
| `GET /api/lots?show=closed&sort=recently_closed` | Anyone | New sort, by `closed_at` newest first, then auction ID. Accepted only with `show=closed`; the card adds `closed_at`. For REQ-25 the list asks for sold and unsold only (`status=sold,unsold`) |
| `GET /api/auctions/{id}/log?only=bids` | Anyone | New filter: bid entries only, paged by `before` as now. Revealed maximums join each bid once closed |
| `GET /api/auctions/{id}/log/file` | Anyone | Adds `start`, a current `price`, and `code` on bid entries (REQ-20); `lot` in every entry under D-1 B |
| Bid refusals from `POST /api/auctions/{id}/bids` | Signed in | The error body adds `support_email` (REQ-18) |

All changes are additions, so REQ-31's check passes against the last release.

## How the parts work

### REQ-18 · Report a refused bid

- **Where the address comes from.** RN rule 14 lets the browser read only three values, so the address does not go through `lib/env.ts`. Instead the API's handler for every bid refusal adds `support_email` from `app/settings.py:92` to the error body. That covers the `AuctionsError` subclasses in `app/auctions/errors.py` and the bid endpoint's `require_confirmed_email` and `require_not_suspended` refusals. The address reaches the browser only on a refusal.
- **What each screen receives.** `components/bid-form/bid-form.tsx` keeps the API's answer whole on every refusal path: `code`, `message` and `support_email`. It records the time the answer arrived. `BidMoved`, `BidEnded` and the review's refusal message receive those along with the lot. Today `bid-form.tsx:91-111, 208` drop the code and `bid-refused.tsx:66-80` takes only the amount.
- **The report.** `components/report-refusal/` shows the address as text, plus, under D-23, a **Report a problem** link to `mailto:`. Its subject and body are those in REQ-18 AC4, each part passed through `encodeURIComponent`. There is no maximum, name or email in it; the bidder's email app adds the sender.
- **Not shown** under "That didn't go through" (no answer), or on panels that replace the form.

### REQ-19 · Fingerprints (D-1, option B)

- **The formula.** `fingerprint(previous, body)` becomes `sha256(previous.encode() + canonical(body))`. `previous` is the entry before's 64-character hex fingerprint, or 64 zeros. `body` is `{"lot", "seq", "kind", "data"}`. `canonical()` (`app/log/fingerprints.py:19`) is unchanged. `previous` is no longer inside the hashed JSON. The file still shows it, and the checks compare it with the entry before. `receipt_code` is unchanged.
- **Every place that hashes:**
  - the writer, `app/log/entries.py:49-75`, which today has the auction ID but not the lot number: `add` reads `Listing.lot_number` through the auction in the same transaction;
  - `app/log/checks.py`, and `web/lib/verify/fingerprints.ts` and `checks.ts` with Web Crypto;
  - the failed-check marking, `web/components/verify-result/faults.ts:104-117`, which rebuilds the old body;
  - `bin/tamper`;
  - the vectors in `tests/vectors/`, regenerated;
  - the separate verifier, STR-35, built on the new formula.

  Each checker also fails an entry whose `lot` differs from the file's. BUG-181's fix, which compares the file with the lot shown, stays its own change.
- **The sample.** `idea/lotline-1268.json` is copied to `tests/vectors/sample-1268.json`. A test-only reader in pytest and in `node --test` chains its records from 64 zeros, hashing `{bidder, lot, seal, seq, time}` with the same `sha256(previous + canonical(body))`. It checks all 19 `hash` and `code` values. The reader lives under `tests/`, not in the app's verifier, because under option B the app's files have a different shape.
- **Inventory first.** New `bin/log-inventory` prints, for the database in `DATABASE_URL`, the number of log entries, closed auctions and `published_fingerprints` rows. Run it on every environment the founder names. If any environment except development shows a log entry or a published fingerprint, stop and ask the founder; nothing here rewrites a log, because RF rule 16 forbids it.
- **Rebuilding development.** `bin/setup` migrates but does not clear data (`bin/setup:2-3, 28-30`). So development is rebuilt by naming a new database in `POD_DATABASE` and running `bin/setup`, `bin/sample-admin` and `bin/sample-data`, as `README.md:53` describes.
- **After the change.** A check runs the app's checkers over every closed auction in the rebuilt sample data. All must pass. This is the same command D-18 proposes for launch.

### REQ-20 · Saved log fields (D-2)

- **Top level.** `SavedLog` in `app/log/public_log.py` adds `start`, the listing's `starting_price_cents`, in every status. `price` is set by status:
  - scheduled, unsold, cancelled: null
  - live: the auction's `current_price_cents`
  - sold: the final price
- **Entries.** Each saved entry adds `lot` (under D-1 B). Each bid entry adds `code`, worked out as `receipt_code(data.bid, hash)`; it is not stored and not hashed.
- **Checks.** `checks.py` and `checks.ts` fail a wrong `code` under "entries unbroken and in order" and name the entry. They fail a `start` that differs from the opened entry's `data.start` when there is one, and a closed file whose `price` differs from the closed entry's. A scheduled cancellation has no opened entry, so only the file's `start` is given.
- **One snapshot.** The whole file is read in one `REPEATABLE READ` transaction, BUG-184's fix, so status, price and entries agree. BUG-97's count comes from the same snapshot.
- **The sample's shape.** If D-2 chooses it, `entries` splits into `bids` and `events`, each with a `seq` in one shared order. That changes the hashed body, so D-1 and D-2 are settled together before STR-35 and STR-37.

### REQ-21 · Live prices on every page

- **Paging.** Watchlist, My bids, My listings and the profile's listings show 24 lots a page with `components/pager/`. So no page asks `lib/live.ts` for more than 24 lots plus the banner's three, far under `MOST_LOTS` (100). The profile's listing rows become a client component that follows its lots. `app/accounts/profiles.py:112-132` gains `page`, `total` and `ends_at`.
- **Old clients.** Without `page`, the four endpoints answer as now for one release. They are not paged by default, so a rolled-back front end with no pager still lists every lot.
- **Receipts and refusals.** `bid-receipt/` and `bid-refused/` read the lot through `withLive`, as the lot dialog does. They show the price as last known while reconnecting.
- **Own lots past 100 (Proposal, D-20f).** `app/live/state.py:84-96` keeps following the 100 live lots ending soonest. `docs/spec.md` states the cap.

### REQ-22 · Receipt wording

One string in `web/components/bid-receipt/bid-receipt.tsx:41`, its test, and KM's `#b-accepted-out`.

### REQ-23 · The bell (proposals under D-5)

- **The list.** `app/notify/notices.py` holds the one query: the user's `notifications` rows whose kind is an auction kind, newest first by `id`, 20 at most. The kinds are `outbid`, `ending_soon`, `won`, `lost`, `sold`, `unsold` and `unpaid`, plus `payment_received` and `listing_removed` once STR-44 and STR-48 add them. Each row resolves to its lot through the same subject its email kind's `write` reads (`app/notify/messages/`). Invite rows (`invite_id`) and account emails are never listed. `routers/notices.py` is thin (RF rule 2).
- **Seen.** The panel posts the newest `id` it showed. Rows inserted after that read stay new, however the requests race. An older row beyond the 20 shown can never be newer than the newest shown, so none is hidden by mistake.
- **Arrival.**
  - A bidder's outbid and close notices come over the live connection. It already sends their standing and each lot's status (`web/lib/live.ts:5-7`); a change for a lot they bid on reloads the list.
  - For the rest (watchers, sellers, payments, removals) the hub gets one more event. When a notification row with a `user_id` is inserted, `NOTIFY user_notices` carries that ID, and the hub sends `{"notices": true}` to that user's connections. The front end then reloads the list. Rows are inserted in two places, `app/notify/queue.py:24` and `app/notify/due.py:62`; both send it.
  - A page also reloads the list when the tab regains focus and once a minute, which covers a dropped connection.
- **The panel.** From 741 pixels it hangs from the bell, 380 pixels wide, at most 480 pixels tall, and scrolls inside. At 740 and below it opens full width under the header. Escape closes it and returns focus to the bell. The outbid notice (STR-30) is unchanged.

### REQ-24 · Bid history in the lot

`lot-dialog.tsx` renders `components/bid-log/` with `only=bids`, four at a time, in its right column after the countdown. It has the existing **Show earlier bids** button and a **View bid log** link; Save stays in the full log. When the live state's `bid_count` or `status` changes, it reloads the first page, so a close shows the revealed maximums. Each page is read in one snapshot, with BUG-97's fix, so a bid and its count agree. The DOM order is the visual order at every width. The dialog keeps its 90% height and inner scroll (KP:525).

### REQ-25 · Verify a bid list

- **The sort.** `_ORDERS` in `app/listings/browse.py` gains `"recently_closed": (Auction.closed_at.desc(), Auction.id)`. `closed_at` is set at both closing and cancelling (`app/auctions/closing.py:44`, `cancelling.py:42`). `Sort` in `app/schemas/lots.py` and the card schema gain the value and `closed_at`. Both typed contracts are regenerated (`bin/generate-client`).
- **The list.** The page asks for `show=closed`, sold and unsold, newest first.
- **No new address.** Selecting a lot opens `components/verify-result/` as a dialog on the Verify a bid page, passing the lot number; today it opens from lot state (`verify-result.tsx:36-62`). BUG-162, about the lost email's button, is not changed here.

### REQ-26 · Time left

`formatTimeLeft` in `web/lib/format.ts` gives:

- a day or more: `2d 4h`
- under a day: `02h 25m 37s`, each part two digits
- under an hour: `12m 30s`
- under a minute: `45s`

`components/countdown/` already re-renders each second. The lot's and the receipt's large figures drop to 1.5rem at 420 pixels and below and do not wrap, so "03h 19m 48s" fits beside the price at 390. Every countdown named in REQ-26 AC2 uses it, My listings included (`web/components/my-listings/my-listings.tsx:77-79`). KP:517 changes to match.

### REQ-27 · Banner

- **The photo.** In `featured-banner.module.css`, from 671 pixels, the photo fills the banner: `position: absolute; inset: 0; object-fit: cover; object-position: right center`. An overlay darkens the left, from `rgb(0 0 0 / 0.72)` at the edge to clear by 65%. `featured-banner.tsx:21-26` asks for a 640-pixel copy today; it asks for the copy that fills 1,280 instead, from the sizes the API already makes.
- **The height.** `min-height: clamp(320px, 29vw, 400px)`, not a fixed height, so a long title or the error message grows the banner instead of being cut off.
- **The copy.** The label is a `<p>` with a CSS red dot. The values are `1.375rem` (22 px), and the second has a left border as the divider. The dots are `aria-hidden` spans, centred at every width, with visually hidden "1 of 3". The heart is a translucent circle with a light ring, red-filled when watched. The previous and next buttons use `rgb(0 0 0 / 0.35)`, a 1-pixel `rgb(255 255 255 / 0.6)` ring and white arrows.
- **Fewer lots (Proposal).** With fewer than two featured lots there are no dots and no buttons.
- **Small screens.** At 670 and below the current stacked layout stays.

### REQ-28 · Catalog controls

- **The controls.** `components/catalog-controls/` puts **Filters** and a sort `<select>` on the heading's line. The select is styled as a pill, and stays native for keyboard and screen readers. **Filters** opens the existing fields in a panel. The panel uses `components/dialog/` at 740 pixels and below, and hangs from the button above that. The URL keeps every filter as today. The count counts the panel's set filters only.
- **Chips and hearts.** Chips get icons from `components/icon/`, "All items", and a grey `--soft` background with no border when unselected. They keep a 44-pixel height for touch. The card heart draws a 36-pixel circle inside its 44-pixel button, placed 13 pixels from the corner.
- **New icons**, in the 24-pixel, 1.75-stroke style: grid, watch, camera, chair, shirt, car, music note, sliders, sort, broadcast, shield, bell, chevron down, and the logo mark.
- **Categories (D-10).** One list in `app/schemas/listings.py` (`Category`). The lists in `web/components/listing-form/listing-form.tsx:18` and `web/components/catalog-controls/view.ts:37` and the seeds read the generated type or a shared constant. For one release the API accepts old values on writes and maps them; reads return new values.

### REQ-29 · Header

- **The logo.** `site-header.tsx` puts an inline SVG mark before "Lotline". The wordmark is 1.75rem and weight 700.
- **The underline.** The current item's underline is drawn at the header's bottom edge. The link stretches to the header's full height, keeping a 44-pixel minimum.
- **Navigation.** `lib/features/browse.ts` renames the item "Auctions". `lib/features/verify.ts` adds `icon: 'shield'`, shown once STR-36 sets `ready: true`.
- **Search.** `search-box` grows to fill the space up to 360 pixels from 961, and shows `<kbd aria-hidden="true">/</kbd>`. At 740 and below its icon opens the field and focuses it. Today it needs a second step (`search-box.tsx:27-39`).
- **The "/" key (Proposal, D-11).** A document listener focuses search on "/". It ignores the key inside an input, textarea, select or editable element, or with a modifier held.
- **The account button.** It adds a chevron after the initials.

### REQ-31 · Endpoint compatibility

- **The baseline.** `./release` tags merged releases `release-*` on the `release` branch (`release:63, 89-96`). `bin/api-compat` runs `git fetch --tags origin`, picks the newest tag matching `release-*` by version order, and reads `api/openapi.json` at that tag. The tag need not be an ancestor of `HEAD`. If no tag exists yet, it says so and passes; once one exists, a missing baseline fails. `.github/workflows/pod.yml`'s type job checks out with `fetch-depth: 0` and tags.
- **What it compares.** It resolves `$ref`s, then fails on any of these:
  - a path or method removed
  - a success status removed
  - a response property removed, or no longer required
  - a property's type changed
  - an enum value removed from a response, or from a request it used to accept
  - a request property or query parameter newly required
  - a request constraint tightened (a lower maximum length, a higher minimum)
- **Exceptions.** A deliberate break goes in `api/compat-exceptions.txt`: the path, the change, the reason and the release it may ship in. The check accepts an exception only for the next release. A reviewer approves the file's change.
- **Limits.** It checks the schema, not behaviour. A change in what an endpoint does with the same fields is caught by the tests, and `docs/spec.md` gains one line: change behaviour only behind a new field or endpoint, kept for one release.
- **Tests.** Fixture schemas cover each kind of break, one addition, an exception, a stale exception and the no-tag case. `checks/types` runs it after `bin/generate-client --check`.

### REQ-32 · Backup before every release (D-14)

`release.config` sets `release.migrations=**`. `./release` (lines 61-72) then sees a change in any release that changes a file and runs `bin/backup` before merging. It stops if the backup fails, as it already does for migrations. A release with no changed file deploys nothing, so it needs no backup (REQ-32 AC3).

The key's name reads oddly with this value. Renaming it changes `./release`, which is pod-works' tooling: a pod-works change, reported to Allan, not made here.

Tests, in the kit's own tests for `./release` or a scratch repository:

- a release changing only `web/` backs up
- a release changing `api/alembic/` backs up
- a failing `bin/backup` refuses the merge
- an identical tree takes no backup

### REQ-33 · Session device (only if D-15 builds it)

`sessions.start()` gains a `device` argument. Both callers pass it from the request's User-Agent through a short table of browsers and systems ("Firefox on macOS", "Safari on iOS", or "Unknown device"): `app/accounts/sign_in.py:39` and `app/accounts/sign_up.py:49`. The raw header is not stored. Sentry already receives the User-Agent through its header allowlist (KS:350, `app/observability.py:52-55`, `web/lib/sentry-options.ts:6`). That is unchanged and is listed in KP's privacy section if D-15 builds this.

### Defects G-1 to G-10

- **G-1.** `bid-form.tsx:126-127` shows "Your maximum is $X." whenever `viewer.maximum_cents` is set on a live lot, not only while leading.
- **G-2.** The out-of-range message names `minimum_cents` to the limit, the range the check uses. BUG-106's minimum above the maximum is fixed with it.
- **G-3.** The words in `bid-review.tsx:63-67` become "Raising your maximum may move the price up by as much as $X." The trigger and cap are unchanged (KP:202-216).
- **G-4.** The live message gains `increment_cents`, read in `app/live/state.py` by the same rule the lot view uses. `withLive` copies it.
- **G-5.** On a receipt, the live provider records the receipt's standing for that lot. A later outbid then counts as leaving the lead.
- **G-6.** `watches.watch` and `bidding.place` insert the `ending_soon` row in their transaction when the lot ends within the hour. The unique key on user, kind and subject keeps it to one, and the send task skips it once the lot has ended.
- **G-7.** Both checkers fail a bid whose `time` is before the previous bid's, or before the opened entry's `starts`, and name it.
- **G-8.** `verify-result/` lists each revealed maximum with its own pass or fail, using the per-entry results the checks already compute.
- **G-9.** `onRequestError` and `logLine` add `user_id` when the request has a session. **Proposal (D-20g):** `logLine` also replaces email-shaped text with "[email]".
- **G-10.** `bin/live-check` uses `curl -sS -o /dev/null -w '%{http_code}'` and requires `200`.

### Story corrections

- **C-1.** STR-36's planned `api/app/log/receipts.py` returns `won: bool` and the winner for a closed auction. The receipt check says so.
- **C-2.** `closing.close` defers `publish` after commit, like the email tasks. A test asserts that the job is queued. **Proposal (D-23):** the result shows its final fingerprint beside the copy's link.
- **C-3.** On deletion, STR-51 clears or replaces every link from the account to rows that name a bidder number or auction: `orders.buyer_id` and `seller_id` point at a shared "Deleted user" row; `ratings.rater_id` is cleared; the account's `notifications` rows are deleted (`app/db/models.py:312-313, 347, 432`). The test joins every table to the deleted account's old ID and finds nothing.

## Migrations

All revisions follow RF rule 15: a new revision on the `app` branch, a working downgrade, expand before contract.

1. **The bell.** `users.notices_seen_id` and the `notifications` index. Expand only; the downgrade drops both.
2. **Session device.** `sessions.device`, only with REQ-33. The downgrade drops it.
3. **Categories, only if D-10 changes the list.**
   - Release 1, expand: the API accepts old and new names on writes and stores the new name. The revision copies every listing's category into `listing_category_before`, then maps old to new. Its downgrade restores from the copy each listing whose category is still the one the upgrade gave it. A listing created or recategorised after the upgrade is mapped back by the reverse table instead (Design to Furniture, Music to Audio, Other to Other), so a seller's later choice is not undone.
   - Release 2: the API stops accepting old names.
   - Release 3: the copy table is dropped.

   `search_vector` is a generated column, so it follows.

REQ-19 has no revision; see its inventory and rebuild above.

## Security and privacy

- `GET /api/notices` and `POST /api/notices/seen` depend on `current_user` and filter by it (RF rule 19). A cross-account test asks for another user's notices and gets only its own.
- `NOTIFY user_notices` carries only a user ID. The hub sends it only to that user's ticketed connections.
- `support_email` is public by nature, and it travels only in refusal answers. The report proposal carries what the bidder saw, without the maximum (P-239). It leaves the browser only when the bidder sends it from their own email app.
- The "/" key never fires inside a field.
- The saved log's new fields hold nothing the log page does not already show.

## Tests

| Item | What the tests check |
| --- | --- |
| REQ-18 | Playwright drives each refusal: ended, cancelled, not open, own listing, too fast, moved, limit, already at the limit, unconfirmed, suspended. Each shows the address, and under D-23 a link whose `href` decodes to the right subject and body, with no maximum. "That didn't go through" and the panels that replace the form show none. pytest: every bid refusal's body has `support_email` |
| REQ-19 | The sample vector gives 19 of 19 in pytest and Node. The regenerated vectors pass in both checkers and the failed-check marking. A log with another lot's entry fails at that entry. `bin/tamper` still produces each failure kind. `bin/log-inventory` prints its three counts |
| REQ-20 | pytest pins the file's shape in each status: scheduled, live, sold, unsold, cancelled before and after opening. A wrong `code`, a wrong `start` and a wrong closed `price` each fail and name the entry. A save racing a close reads one snapshot |
| REQ-21 | Playwright: a profile listing's price changes within 1 second of a bid. 130 watched lots show 24 a page, and a bid on a lot on page 6 updates it while page 6 is open. The receipt's price follows a later bid. pytest: `page` and `total` on all four endpoints; without `page`, every lot, as before |
| REQ-22 | A component test for the tie case, and the worked example end to end |
| REQ-23 | pytest: only auction kinds, newest first, at most 20, rows with email turned off included. `has_new` follows `notices_seen_id`. A notice inserted between the list and the seen post stays new. Seen is idempotent and per user. Playwright: an outbid lights the dot within 1 second; a seller's sold notice lights it within 1 second over the live connection; opening clears it; a notice opens its own lot; the panel scrolls with 20; the empty state; Escape returns focus |
| REQ-24 | Playwright: four bids, no openings or extensions; Show earlier bids; a new bid at the top within 1 second; revealed maximums after the close; "No bids yet."; at 390 the DOM order equals the visual order |
| REQ-25 | pytest: `recently_closed` orders by `closed_at` and is refused with other views. Playwright: selecting the Technics under Verify a bid shows its nine matching bids and a $780 price; no cancelled lot is listed |
| REQ-26 | Unit tests for `formatTimeLeft`: 2d 4h; 1d 0h; 23h 59m 59s; 02h 25m 37s; 12m 30s; 45s |
| REQ-27 to REQ-29 | Playwright at 1280 and 390. The banner photo fills the banner from 671; at 1,200 by 750 the first card row's top is visible; a 90-character title grows the banner without cutting text; the error fits; the watched heart is red; one featured lot shows no dots or buttons. The filters panel opens and keeps the URL. "/" focuses search but not inside a field. The bell, logo mark, shield and chevron have their names. The existing contrast test covers any colour change |
| REQ-31 | Fixture tests for `bin/api-compat`, listed above |
| REQ-32 | The four release cases above |
| REQ-33 | pytest: labels for common User-Agents, "Unknown device" otherwise, at sign-in and sign-up |
| G-1 to G-10 | One test each, as written in `prd.md`'s "Fix" column. G-6: a watch 30 seconds before the end sends one email |

## Rules and release keys

- `rules/fastapi.md` and `rules/nextjs.md` are unchanged. New endpoints follow RF rules 2, 19 and 26. New front-end calls go through `lib/api/` (RN rule 3). No new value reaches the browser's three (RN rule 14).
- `checks/types` gains `bin/api-compat`.
- `release.config`: `release.migrations=**`, only under D-14.

## Assumptions

- No environment the founder runs holds real auctions or a published fingerprint yet. The founder has not deployed: `release.deploy=no`, and BUG-182 records that the deploy steps fail. REQ-19's inventory checks this rather than assuming it.
- STR-36 builds the Verify a bid page and turns on its navigation item before REQ-25 and REQ-29 AC4.
- STR-44 and STR-48 add the payment-received and listing-removed notification kinds. The bell picks them up through its kind list.

## Suggested stories

For pod-works to cut as it sees fit, in order of harm and of what must come before STR-35 and STR-37.

1. Fingerprints, the sample vector and the inventory (REQ-19), with the saved log fields (REQ-20). Before STR-35 and STR-37.
2. Report a refused bid (REQ-18), the tie wording (REQ-22), and G-1, G-2 and G-3 in the bid form.
3. Live prices everywhere (REQ-21), with G-4 and G-5.
4. The bell (REQ-23).
5. Bid history in the lot (REQ-24).
6. Verify a bid's closed list (REQ-25) inside STR-36, with C-1. G-7 and G-8 in the checkers.
7. Time left with seconds (REQ-26).
8. The banner (REQ-27).
9. Catalog controls, chips and categories (REQ-28).
10. Header and button text (REQ-29, REQ-30).
11. The compatibility check, backups and the live check (REQ-31, REQ-32, G-10).
12. G-6 (ending-soon rows) and G-9 (front-end logs).
13. Session device (REQ-33), only if D-15 builds it.
