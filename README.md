# Lotline

Lotline is an invite-only web app for auctions that end fairly and that anyone can check. Sellers list items. Bidders set a private maximum and the app bids for them. After the close, anyone can confirm from the public bid log that no bid was changed. Payments run only in a payment provider's test mode, so no real money moves.

It is for invited bidders, sellers and admins in the United States. This README is for the people who build and run it.

So far the repository holds the frame: one start page, signing in and out, resetting a forgotten password, inviting a person, joining by invite, confirming an email, reading the admin log, finding and removing a listing, choosing which emails to get, describing an item with photos, previewing and publishing it, opening its auction on time, browsing and searching auctions, opening a lot, the checks and the release scripts. The features follow, story by story, in `stories/`. Their tables, endpoints, background tasks and pages are already in place. Until a feature's story is built, its endpoints check who is calling and then answer 501 with the code `not_available`, its pages answer 404, and `ready: false` in its file in `web/lib/features/` keeps it out of the menus.

| Folder | What it holds |
| --- | --- |
| `web/` | The front end: Next.js on Node.js 26 |
| `api/` | The API and the worker: FastAPI on Python 3.14, with PostgreSQL 19 |
| `bin/`, `checks/` | Scripts for setup, local work and releases, and the three checks |
| `docs/` | The requirements, the technical plan and the [deploy runbook](docs/deploy.md) |

## Set up a fresh clone

You need macOS or Linux, with `git`, `curl` and Docker running. `bin/setup` installs uv and Node.js 26 in `.tools/`, inside this folder, when the computer lacks them. uv fetches Python 3.14.

```
bin/setup          # dependencies, git hooks, PostgreSQL and its tables, and a browser for the tests
bin/sample-admin   # a sample admin
bin/sample-data    # a bidder, three sellers, 13 lots with their bids and some entries in the admin log
bin/dev            # starts everything; Ctrl+C stops it
```

Open <http://localhost:3000>. Running `bin/setup`, `bin/sample-admin` or `bin/sample-data` again changes nothing. The sample admin comes first, because the sample log entries are theirs.

Choose **Sign in**. Every sample account has the password `sample-password`:

| Email | Who |
| --- | --- |
| `priya@example.com` | Priya Raman, a bidder |
| `theo@example.com` | Theo Lindqvist, a seller |
| `maximiliana.f@example.com` | Maximiliana Featherstonehaugh, a seller |
| `garage@example.com` | Stuttgart Garage, a seller |
| `admin@example.com` | Dana Whitfield, an admin |

`ines.okafor@example.com`, Ines Okafor, has no password: she only bid on the closed Technics sale.

To invite someone, sign in as the admin and choose **Admin pages** in the profile menu. `bin/sent-mail` then prints the email with its link. Use an address without an account. Sign out before you open the link, because someone signed in is sent to the browse page. The link leads to the form that creates the account. Then `bin/sent-mail` also prints the email that confirms the new account's address. Until its link is opened, the account cannot bid or sell.

To read what admins have done, choose **Admin log** on the admin pages. The sample entries show an invite not yet used, one used and one expired, and an account since deleted.

To remove a listing, sign in as the admin and choose **Listings** on the admin pages. Type part of a title or a lot number in **Title or lot number** and press Enter: try `braun` or `1309`. No search lists every published listing, newest first. **Remove** beside a scheduled or live lot opens "Remove this listing?", which needs a reason of up to 500 characters and keeps what was typed when it refuses one. **Remove listing** cancels the auction: the page says "Lot 1309 is cancelled and recorded in its public log.", the lot says "This auction was removed by an admin. No one won, and no payment is due." and its log ends with **Cancelled · Removed by an admin**, its maximums still sealed. The reason is only in the **Admin log**. With `bin/dev` running, `bin/sent-mail` prints one email to the seller and one to each bidder, none with the reason. Each row's price, bid count and status follow the lot live, as on My listings: bid on lot 1309 as Priya in another browser and the row moves within a second, and a bid that arrives while "Remove this listing?" is open is counted there too, naming the bidders who will get an email. A lot that has ended is refused with "This auction has ended." Loading the sample data again leaves a removed lot cancelled: name a new database in `POD_DATABASE` for a fresh one.

To choose which emails an account gets, sign in and choose **Settings** in the profile menu. The emails it lists come with later stories.

To delete an account, invite and join with a new address (see above), so it has nothing to settle, then choose **Settings**, then **Delete account** at the bottom. The dialog says what is erased and asks for the password: a wrong one says "That password isn't right." and changes nothing. With `sample-password` the account's email, name and password are erased, every browser signed in to it is signed out, and its scheduled listings and live ones without bids are cancelled, each with a log entry. Its bids stay in the public logs with no link to it, closed listings and admin log entries about it say "Deleted user", the ratings it wrote name no one, and its orders keep their amounts but point to one shared "Deleted user" row. Emails still waiting for it are never sent, and the address can be invited again. Signed in as Priya, who has not paid for the Technics, the same steps say "You have 1 order to pay. Come back when they're settled." instead, with **See My bids**: a live bid, a live listing with bids and an order awaiting payment, as buyer or seller, each refuse it.

To start a listing, sign in as Theo and choose **Sell**. Add a few photos: each shows once the worker has made its smaller copies. A file that is not a JPEG, PNG or HEIC, or is over 10 MB, is refused. Fill in the other fields and choose **Preview** to see the lot as others will. Each empty or wrong field shows what it needs. The location is a city and state, such as "Salem, OR", of up to 60 characters: "x" shows "Enter the item's city and state." beside it, in the draft, at publishing and when editing. Listings saved before this rule keep their location. What you type is saved by itself, so the draft is still there after a reload. A wrong value is not saved: the last right one stays in the draft. Only Theo can see it until they choose **Publish** on the preview. It then gets its lot number, from 2001 up. With **Now** it is Live at once. With a set time it is Scheduled, and the worker, which `bin/dev` runs, opens it at that time. The start page lists it once it is Live, and **See my listings** leads to it.

To see what an account has published, choose **My listings** in the profile menu. Theo has 13 sample lots: live, scheduled, the sold Technics and the unsold lamp. Priya has none, so the page offers **Sell an item**. Each title opens its lot. Cancelled lots show **Cancelled**, as below.

To edit a listing, choose **Edit** beside it on My listings. Only a listing with no bids has the button: in the sample data that is lot 1312, the scheduled Masi bicycle, and any lot you publish yourself. A scheduled listing can change everything, under the same rules and messages as a new one, and opens at its new start. Once it is Live, the starting price, start time and length are fixed and the page says why. Photos change at once: an added one shows on the lot when its smaller copies are made, and the last photo cannot be removed. If a bid arrives before you choose **Save changes**, nothing is saved and the page says "This auction has a bid, so it can't be changed."

To cancel a listing, choose **Cancel** beside **Edit** on My listings, which in the sample data is lot 1312, and then **Cancel listing** in "Cancel this listing?". **Cancel listing** beside **Save changes** on its edit page does the same and goes back to My listings. **Keep listing** changes nothing. The row then shows **Cancelled** with no buttons, the lot leaves the live and scheduled views, and <http://localhost:3000/lots/1312> stays, saying "This auction was cancelled." with no bid form. Its log ends with **Cancelled · Seller**, shown on the page with no bid count. A bid on it is refused with "This auction was cancelled." It cannot be reopened or edited. If a bid arrives first, nothing changes and a dialog says "This auction has a bid, so it can't be changed." Loading the sample data again leaves it cancelled: to have the bicycle back, name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`.

The sample data publishes 15 lots: 12 live ones, lot 1312, which starts a day later, and two that have closed (see "To see a close" below). The Eames chair is Maximiliana's, the Porsche is Stuttgart Garage's and the rest are Theo's. Their times count from when you first load them, so the first ends after 12 minutes and the last after almost 6 days. The start page lists the live ones, ending soonest first, and leaves each out once its time is up. Above them, the banner shows the three live lots with the most bids, one at a time: the Porsche (47 bids), the Rolex (31) and the Eames chair (26). Its arrows go round them. It is hidden while searching, filtering or choosing another view under **Show**, and it is left out, with the lots still listed, when its call to the API fails. It shows 24 to a page, so publish 13 more to see a second page. Above the lots, choose **Cameras**, open **Filters**, enter $2,600 as the highest price and choose **Apply** to leave only the Hasselblad, or open **Filters**, choose **Scheduled** under **Show** and choose **Apply** to see lot 1312 with its start. The page's address keeps the filters.

The category row above the catalog starts with **All items**, then Watches, Cameras, Design, Fashion, Cars, Music and Other, each with its icon, and the Sell form offers the same seven. In the sample data **Music** holds the Gibson and the Braun radio, **Design** the Eames and Wegner chairs, the Noguchi lamp and the screen print, and **Fashion** is empty, so it shows **Clear filters**. The category revision moved existing listings: Furniture, Lighting and Art to Design, Audio and Instruments to Music, and Bicycles to Other. For one release the API still takes the ten old names on a listing's writes and in the browse filter, such as `GET /api/lots?category=Lighting`, and answers with the new ones. Its downgrade puts each old name back.

To search, type in the header's box and press Enter: try `hasselblad`, `chrome` (from the Leica's description), `cameras`, `Portland` or the lot number `1308`. Below 741 pixels the box is behind the search icon. A search looks in title, description, category, lot number and location, keeps to the view under **Show** and combines with the filters, and the address keeps it as `q`. `chrome espresso machine` matches nothing and shows **Clear filters**, which clears the search too. Open **Filters**, choose **Closed** under **Show** and choose **Apply** to see the Technics and the lamp. To see all 12 live lots again, name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`. Their photos are drawings. The sellers have bid on each other's live lots: lot 1308 has 47 bids, a price of $128,500 and a leader whose hidden maximum is $129,000. Priya has no bids on the live lots yet. Loading the data again adds no lots, adds bids only to live lots that have none, and puts back any missing photo file.

To open a lot, choose its card on the start page, or go to its own address, such as <http://localhost:3000/lots/1308>. Below the price it says what you can do: a visitor is asked to sign in, Theo cannot bid on their own lots, Priya sees the bid form, and an account that has not confirmed its email can ask for a new link. <http://localhost:3000/lots/1312> is the scheduled lot.

To watch a lot, sign in as Priya and select the heart on its card, on the banner or on the open lot. It does not open the lot, and every heart for that lot turns red and filled at once. Search for `hasselblad`, watch it and reload: the heart stays on. **Watchlist** in the header lists the lots Priya watches, sold, unsold and cancelled ones too, with their status. Selecting a heart there takes the lot off the list, and with none left the page says "Nothing saved yet. Select the heart on a lot to watch it." with **See live auctions**. Signed out, a heart asks you to sign in and saves nothing. Each account sees only its own watchlist. The ending-soon email for watched lots comes with STR-41.

To bid, sign in as Priya and open lot 1308. The field starts at $129,000, one increment above the price, and plus and minus move it by one increment. A wrong amount, such as $100,000, stays in the field with the lot's range. Enter $131,000 and choose **Review bid**, then **Confirm bid**: the receipt shows bid 48 with its code, leading at $129,500, and **View lot** shows "You're winning" with Priya's maximum and 48 bids. Load the sample data into a new database to try $129,000 instead: the bid is accepted, but the earlier bidder still leads at $129,000, so the receipt offers **Raise bid**. Only Priya sees their own maximum. Other accounts, and the API's answer to them, never show it.

When a bid can't be placed, the review says why and keeps the amount. To see the price move, open lot 1308 as Priya, review $131,000, and meanwhile bid $131,000 as Maximiliana and then $135,000 as Theo in another browser: **Confirm bid** shows "The price has moved" at $131,500, with Priya's $131,000 kept and the new range. A lot that ends during the review says "Bid not accepted" and that there is no receipt. More than 20 bids in a minute from one account say "You're bidding too fast. Wait a minute and try again." A failure, or no answer in 10 seconds, says "That didn't go through. Try again.", and **Confirm bid** again never places a second bid. To see a leader warned that a raise may move the price, bid $645 on lot 1302 as Priya, then sign in as Stuttgart Garage (`garage@example.com`) and review $700: the review says "Raising your maximum may move the price up by as much as $10." A suspended account sees why it can't bid in place of the form. Each refusal of a sent bid, such as the moved price, the ended lot or bidding too fast, also shows the `SUPPORT_EMAIL` address and **Report a problem**, which opens an email to it naming the lot, the time and the message, never the maximum. The shared failure message and the panels shown in place of the form offer no report.

To see live updates, open the start page in one browser and lot 1308 in a second, and bid $131,000 as Priya in a third. Within a second, without a reload, the Porsche's card and the banner show $129,500 and 48 bids, and so does the lot in the second browser, whose field, its range and an open review move to the new price too. A lot that opens, is cancelled or is removed with its page open shows what a reload would. Signed in as Stuttgart Garage, My listings shows the same. A bid in the last two minutes moves the end on every page too. Each page connects straight to the API's `/ws` on `API_HOST` and asks for the lots it shows. Your own status and notices come with STR-30, and "Reconnecting" with STR-31.

To see an outbid, bid $131,000 on lot 1308 and $6,000 on lot 1291 as Priya, then open **Settings** or any other page. In a second browser, bid $140,000 on lot 1308 and $7,000 on lot 1291 as Theo. Within a second Priya's page shows "You've been outbid on the 1989 Porsche 911 Turbo." and the same for the Eames chair, each with **View lot** and **Close**. **View lot** opens the lot with "You've been outbid" and the field at $132,000 (or $6,050). On a lot's own page the status changes from "You're winning" to "You've been outbid" without a reload. Raising your own maximum while leading brings no notice, and after **Sign out**, in that tab or another, or a password reset, the page is sent the lot again without the status at once and gets the public updates only from then on. Each API copy hears of the ended session from PostgreSQL; a check every 2 seconds is the backstop. A lot bid on in another tab or on another device joins the page's notices within 2 seconds too. A signed-in page proves who it is with a one-minute ticket from `POST /api/live-tickets`, used once, as its live connection's first message. The ticket belongs to the session that asked for it, and works only while that session lasts.

To see a profile, choose the seller's name after "Sold by" on a lot, such as Theo Lindqvist on the Leica, or choose **My profile** in the profile menu. It shows the average rating, the number of ratings, the number of orders left unpaid, the latest 20 comments and the account's published listings. Priya has no ratings, so hers says "No ratings yet." Sample ratings are given on paid sample orders, both sides rating each other, and the sample data's one order, the Technics sale's, is not paid yet (see "To pay" below), so for now every profile has none.

To see a close, open lot 1254, the Technics SL-1200 MK2. It closed a day before the sample data was loaded, with nine bids: the bid form is replaced by the winning price, $780, the winner, Bidder 4, and when it closed. Signed in as Priya, who is Bidder 4, it says "You won" and "That’s you". Its order holds the $780 price, the 5% fee of $39, the $741 owed to Theo, and a deadline 48 hours after the close. Lot 1249, the paper lamp, closed with no bids: it shows Unsold, its $45 starting price, when it closed, "No bids, so there is no winner." and its log. To watch one close, open lot 1308 with `bin/dev` running and move its end a few seconds ahead in the database: within a second of the end the worker closes it, and the open page turns Sold, with Bidder 1 as the winner, without a reload. The worker checks every 250 ms, closes each auction once even when two workers run, and closes anything overdue on its first pass after a restart. At the close the log gains a revealed entry with every bid's maximum and salt, then the closed entry, which is always last. The close also writes its emails, which the worker's minute sweep sends and `bin/sent-mail` prints: "You won" with the price and payment deadline to the winner, "You didn’t win this one" to every other bidder, and "Your item sold" with the fee and amount owed, or "No bids this time", to the seller. Lost and unsold emails follow each account's Settings; won and sold always go. After `bin/sample-data` with `bin/dev` running, the Technics sale and the lamp send these within a minute.

To see an order, sign in as Priya and open lot 1254, the Technics sale she won: **Pay $780** opens its order, and so do **Pay** beside it on **My bids** and the button in the "You won" email. Once the order is Paid or Unpaid, the lot and My bids show **View order** in its place. It shows the photo, "Awaiting payment", the seller, the $780 price and the day and time to pay by, 48 hours after the close, with no fee. Signed in as Theo, **Order** beside the Technics on **My listings**, or **View order** in the "Your item sold" email, opens the same order with the buyer, the deadline, the $39 fee (5%) and the $741 owed. Anyone else, an admin too, is told "Order not found", and a visitor is sent to sign in. To see the Paid look without paying, change the order in the database: `status = 'paid'` with a `paid_at` shows "Paid" and when Priya paid. For the Unpaid look, see "After 48 hours" below. Loading the sample data again does not change an order back, so name a new database in `POD_DATABASE` for a fresh one.

To pay, sign in as Priya and choose **Pay $780** on the Technics order. The sample sale closed a day before loading, so about a day is left to pay. **Pay $780** opens the payment page, which `bin/dev` serves from `api/local/stripe.py` in place of Stripe's, so no keys are needed and no money moves. Enter `4242 4242 4242 4242` and choose **Pay $780**: back in the app the order says "Confirming your payment" until the API has asked for the result, then "Paid" with when. `bin/sent-mail` then prints "Payment received" to Priya and to Theo, within a minute. Any other card, such as `4000 0000 0000 0002`, is declined on that page; **Back to Lotline**, then or without paying, shows "The payment didn’t go through. Try again." and the order still waits. **Pay** in a second tab opens the same page. The page sends the API a signed event at `/api/stripe/webhook`, which is stored once by its ID; the buyer's return settles the order even if no event arrives. The database keeps only Stripe's session reference, never card details. To use a real Stripe sandbox, set `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` from it, leave `LOCAL_SERVICES_URL` unset and point a webhook for `checkout.session.completed` and `checkout.session.expired` at `https://<API_HOST>/api/stripe/webhook`, with cards as the only payment method. The app keeps the first Stripe account and mode it uses: a key for another account or mode, such as a new sandbox's, stops payments with a message on the buyer's order, and no order turns Unpaid until a key for the first account is back. So name a new database in `POD_DATABASE` when you switch to a sandbox or to a replaced one. A new key for the same account keeps working.

To rate the seller, pay for the Technics order as Priya (see "To pay" above), or mark it paid in the database with `status = 'paid'` and a `paid_at`. Priya's Paid order then shows **Rate Theo Lindqvist** with five stars, an optional comment and "Up to 500 characters. Ratings are public and can’t be changed." **Post rating** with no stars says "Choose 1 to 5 stars." and keeps the comment, and a comment over 500 characters says "Keep the comment to 500 characters." Choose 5 stars and **Post rating**: the order says "You rated Theo Lindqvist 5 stars." in place of the form, and Theo's profile shows the rating, its comment and the new average. A rating can't be changed, and a second one is refused. Theo's side of the order has no form, because sellers rate no one. Once a Paid order's seller has deleted their account, the buyer's order has no form either, and a rating sent from a page opened before is refused with "This seller deleted their account, so they can't be rated.", and a suspended buyer is told "Your account is suspended." The buyer's Paid and Unpaid orders show no photo. Loading the sample data again keeps the rating, but on a paid sample order it also adds the sample ratings of both sides, so name a new database in `POD_DATABASE` for a fresh one.

After 48 hours, an order nobody paid becomes Unpaid, for good. To see it, with `bin/dev` running, end the Technics order's time: `UPDATE orders SET pay_by_at = now() - interval '1 minute'`. **Pay $780** is then refused with "The 48 hours to pay have ended, so this order can't be paid now." and no payment page is made. Within a minute the worker's sweep closes any payment page still open, asks Stripe for its result and only then marks the order Unpaid, so a payment completed before that close counts as Paid even if its event never arrived. A page made in the order's last half hour stays open past the deadline, as Stripe's are, until the sweep closes it. Priya's order then says "The 48 hours to pay ended on …" and that it can't be paid now, and Theo's says "Priya Raman didn’t pay within 48 hours. The order is closed, and you can list the item again." with **Sell an item** and no price rows. `bin/sent-mail` prints one "Technics SL-1200 MK2 wasn’t paid for" email to Theo, unless Theo turned off "A buyer doesn't pay" in Settings; the order changes either way. If Stripe can't be reached, the order keeps waiting and the next sweep settles it; a worker that was down settles it on its first sweep. Loading the sample data again does not change it back, so name a new database in `POD_DATABASE` for a fresh one.

To verify a result, open lot 1254 and choose **Verify result**. The page fetches the saved log once and runs every check in the browser: entries unbroken and in order, all 9 maximums match their seals, the rules give the same winner and price, no bids after the end and no bids from the seller. "Result verified" shows Bidder 4, the $780 price, the $790 winning maximum, the runner-up's $770 and the $10 increment, with a pass for each check. The final fingerprint says "Not published yet." until the lot's public copy exists. With `bin/dev` running, the worker's sweep publishes each closed lot within a minute of loading the sample data, and the worker publishes a lot it closes as soon as the close is saved: one commit for each lot, `lots/<lot>.json` in `FINGERPRINT_REPO`, holding the same file as **Save log**. The result then shows the final fingerprint, says the public copy's must be the same, and links to the copy through **Compare with the public copy**. `bin/dev` serves that repository from `api/local/github.py`, in memory, so restarting it empties the repository; reload the sample data into a new database in `POD_DATABASE` after a restart, because a file already there is never replaced, and a different one is left alone and reported. To publish to a real public repository, set `FINGERPRINT_REPO` (owner/name) and `FINGERPRINT_REPO_TOKEN`, a fine-grained token that may write that repository's contents, and leave `LOCAL_SERVICES_URL` unset. If GitHub can't be reached, the task tries again for about an hour and the sweep after that; a refused token is reported to Sentry, without the token. **View bid log** now shows each bid's revealed maximum and whether it matches its seal, and **Save log** on a closed lot includes every maximum and salt and the recorded winner and price. On lot 1249, the lamp, the checks pass and say "No bids, so there is no winner." Live and cancelled lots have no **Verify result**, and their maximums stay sealed. `api/app/log/checks.py` runs the same checks in Python. Both copies are tested against the shared logs in `tests/vectors/auctions/`; after changing `make.py` there, write them again from `api/` with `PYTHONPATH=. uv run python ../tests/vectors/auctions/make.py`.

To verify a bid, choose **Verify a bid** in the header and enter a receipt code, such as one from **Save log** on lot 1254: spaces around it and capitals don't matter. "Receipt found" fetches the lot's saved log and checks the code in the browser. For the Technics sale it shows "Fingerprint matches the log" and "Maximum matches its seal", each with Pass or Fail, marks the bid, with its code, in its place in the log and says "This bid won at $780." for Priya's bids or "This bid did not win. Bidder 4 won at $780." for the others. Its **Verify result** runs the lot's checks there and then, with no lot to open. For a live lot it shows the bid number, when it was recorded, the fingerprint check and the time to close, and every maximum but your own stays sealed; a cancelled lot's stays sealed too. A code that matches no bid stays in the field with "No receipt matches that code. Check it and try again.", and an empty field says "Enter a receipt code." Signed in as Priya, **Your receipts** lists her two Technics bids, each with **Check**; an account with no bids has no list. After a bid, **Check receipt** on its receipt opens this page with the code checked. `bin/tamper 1254 maximum 6 460` makes bid 6's seal check fail.

To see a check fail, spoil the Technics sale with `bin/tamper`, then choose **Verify result** on lot 1254:

```sh
bin/tamper 1254 maximum 6 460   # bid 6's revealed maximum becomes $460: "Bid 6 doesn’t match its seal."
bin/tamper 1254 winner 3        # the recorded winner becomes Bidder 3, and the log stays as it was
bin/tamper 1254 remove 5        # bid 5's entry leaves the log: "The log breaks at bid 6."
```

"Check failed" says that the log and the recorded result disagree, names the entry, and shows Pass or Fail beside each check. **View bid log** says "Check failed at bid 6." and marks that entry in red, and **Save log** still downloads the log as it now is. `bin/tamper` turns the log's append-only trigger off for its one change and on again, so it lives in `api/local/`, outside the app, and refuses to run with production settings. Loading the sample data again does not undo it: name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`.

Every entry's fingerprint is the founder's formula: the SHA-256 of the previous fingerprint (64 lowercase hex characters, 64 zeros for the first) followed directly by the canonical JSON of `{lot, seq, kind, data}`. **Save log** gives `start` and `price` at the top (the current price while live, the final price once sold, empty otherwise), `lot` on every entry and `code` on every bid. `tests/vectors/sample-1268.json`, the founder's sample, gives all 19 of its `hash` and `code` values in pytest and in Node. Logs saved before this formula no longer verify, so rebuild development once: name a new database in `POD_DATABASE`, then run `bin/setup`, `bin/sample-admin` and `bin/sample-data`.

To check a saved log without the app, use the separate verifier, which needs only Node.js (see [tools/verifier/README.md](tools/verifier/README.md)):

```
node tools/verifier/verify.mjs lotline-1254.json   # each check with Pass or Fail, then the winner and price
```

It exits 0 when every check passes, 1 when one fails (naming the entry, as the page does) and 2 when the file is not a bid log. For a live, scheduled or cancelled lot it checks only the entries, because the maximums are still sealed. `bin/verify-all` runs it over the saved log of every closed auction of the deployment `API_HOST` names, and fails if any fails. `bin/log-inventory` prints how many log entries, closed auctions and published fingerprints the database in `DATABASE_URL` holds.

To read a lot's bid log, choose its number of bids, such as **47 bids** on lot 1308. The log lists the newest entry first, with each bid's number, bidder number, "Sealed" in place of its maximum, receipt code and time. **Show earlier bids** goes back to the opened entry, and **Save log** downloads the whole log as `lotline-1308.json`, with no maximum or salt while the lot is live. Cancel lot 1312 as Theo, as above, to see a cancelled lot's log. Remove a lot as the admin, as above, to see **Cancelled · Removed by an admin**.

To reset a password, choose **Forgot password?** on the sign-in page and enter a sample account's email. `bin/sent-mail` prints the email with its link, which works once, for 1 hour. The account then keeps the password you chose, whatever the table says. Each account gets at most 5 links an hour. Past that the page gives the same answer and sends nothing.

Five wrong passwords in 15 minutes pause sign-in for that email for 15 minutes. A password reset ends the pause. `bin/sample-session priya@example.com` still signs in without the page: it prints a value for a cookie named `lotline_session`.

No real keys are needed. `bin/dev` runs small stand-ins for the outside services, from `api/local/`. `bin/sent-mail` prints the messages the app has sent since `bin/dev` started. Uploaded photos are kept in this computer's temporary files. These stand-ins and every command above that reads or adds sample data refuse to run with production settings.

`POD_PORT` moves the ports (the front end takes it, the API the next, the stand-ins the one after) and `POD_DATABASE` names the database. Without them, local work uses 3000 and `lotline_dev`, and the checks use 3100 and `lotline_test`, so both can run at once. PostgreSQL itself is on port 54329.

### Settings

Local work and the checks need no settings of yours: they load the made-up ones in `checks/env.sh`. To try a real sandbox key, load that file yourself and change one:

```
source checks/env.sh
export STRIPE_SECRET_KEY=...
bin/dev
```

Production needs every one of these and does not start without them. [docs/deploy.md](docs/deploy.md#settings) says what each is for and which process needs it.

`APP_HOST`, `API_HOST`, `API_INTERNAL_URL`, `RELEASE_COMMIT`, `DATABASE_URL`, `SEAL_KEY`, `CSRF_SECRET`, `MAIL_FROM`, `SUPPORT_EMAIL`, `ADMIN_EMAIL`, `POSTMARK_API_TOKEN`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_PUBLIC_BUCKET`, `R2_PUBLIC_BASE_URL`, `SENTRY_DSN_API`, `SENTRY_DSN_WEB`, `FINGERPRINT_REPO`, `FINGERPRINT_REPO_TOKEN`

`APP_ENV` is `local` on a developer's computer and unset in production.

### Search at scale

To check the speed of search with 100,000 listings, add them to a local database. Running it again adds nothing.

```
export POD_DATABASE=lotline_dev   # the database bin/dev uses
source checks/env.sh
(cd api && uv run python -m app.seed --load-test)
```

They are made-up lots numbered from 1,000,000, by `load-test@example.com`: one in ten scheduled, one in ten closed unsold, the rest live. They use the sample drawings, so run `bin/sample-data` first to see their photos. They have no bids and no log entries, so they are for timing searches and pages, not for bidding. Name a new database in `POD_DATABASE` to be rid of them.

## Checks

GitHub runs these three on every pull request, beside a scan for secrets and the test lock. Each installs what it needs.

```
checks/test     # migrations up, down and up; pytest; Node's test runner; Playwright
checks/lint     # Ruff, ESLint, known vulnerabilities, and the rules in rules/
checks/types    # mypy, TypeScript, whether the front end's client matches the API, and bin/api-compat
```

`checks/types` needs the network. Its last step, `bin/api-compat`, fetches the `release-*` tags from GitHub and fails when `api/openapi.json` drops anything the newest release published, or with "cannot reach GitHub to fetch release tags" when offline. A deliberate break is one tab-separated line in `api/compat-exceptions.txt`: the newest release tag, the method and path, the change as the check prints it, and the reason. See [Endpoints stay compatible](docs/deploy.md#endpoints-stay-compatible).

`checks/test` empties its own database each time. To run part of it, load the same settings first:

```
source checks/env.sh
(cd api && uv run pytest tests/accounts)
npm --prefix web run test:e2e
```

`PLAYWRIGHT_BROWSER` chooses the browser engine for the Playwright tests: `chromium` (the default), `firefox` or `webkit`. `bin/setup` installs the one it names.

The published proof tests (REQ-17) run before launch, not on every pull request. `proof/run auctions`, `proof/run payments`, `proof/run access` and `proof/run load` run the auction, payment, access and load ones in a production-like Docker Compose setup and write the result to `proof/results/`; [proof/README.md](proof/README.md) says what each does. `proof/operations/run` runs the backup restore, rollback and deploy proofs the same way ([proof/operations/README.md](proof/operations/README.md)).

After a change to an endpoint, run `bin/generate-client`. It writes `api/openapi.json` and the client in `web/lib/api/generated/`.

## Deploy, release and roll back

No host is chosen yet, so nothing deploys by itself. [docs/deploy.md](docs/deploy.md) has the steps for a standard host:

- [First deploy](docs/deploy.md#first-deploy) and [later deploys](docs/deploy.md#later-deploys)
- [Roll back](docs/deploy.md#roll-back)
- [Back up](docs/deploy.md#back-up) and [restore](docs/deploy.md#restore). The worker backs up the database every 24 hours, keeps the latest 30, tests a restore every 30 days and alerts Sentry when either is overdue.
- [Upgrade Procrastinate](docs/deploy.md#upgrade-procrastinate)

A release is a pull request from `main` to `release`, opened and merged with `./release`. It runs `bin/backup` first, and stops before merging if the dump is not stored, whenever the release changes any file. So every release needs the production `DATABASE_URL` and R2 settings (`R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`) on the computer that runs it; see [later deploys](docs/deploy.md#later-deploys). Afterwards `bin/deployed-commit` prints the commit both apps run, and `bin/live-check` checks that both apps and the worker are healthy and that the newest closed auction's log verifies. Before launch, `bin/verify-all` and the rest of the [launch checklist](docs/deploy.md#launch-checklist) must pass.
