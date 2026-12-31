# Proof tests

The published proof tests of REQ-17. Each one's script and results are published, failures included, and none may fail at launch (the launch checklist in [docs/deploy.md](../docs/deploy.md#launch-checklist)). They run before launch, not on every pull request.

## Run them

```
proof/run auctions              # every auction proof
proof/run auctions rush seller  # only those named
proof/run payments              # the repeated payment event
proof/run access                # the cross-account probes and the reset timing probe
proof/run load                  # the load at the close, search at scale and page speed (k6)
```

It needs Docker with Compose and Playwright's Chromium, which `bin/setup` installs. It runs `bin/setup --tools` first, for uv, Node.js 26 and both apps' packages, then builds the images from this commit, starts a fresh setup, runs each test, writes the result file and removes the setup. It exits 0 when every test passes and 1 when any fails. The result file's path prints last. The first build takes several minutes; the auction run takes about ten, the payment run about six, the access run about twenty and the load run about ten.

## The setup

[compose.yaml](compose.yaml) is a production-like setup for tests only, not a deploy setting:

- two API copies and two front ends (`next build`, then `next start`), behind one load balancer (nginx) that shares requests and WebSocket connections between the copies;
- one worker, with its closer loop and Procrastinate tasks, on its own share of the processor (one CPU), as [docs/deploy.md](../docs/deploy.md) asks;
- PostgreSQL 19, migrated with `alembic upgrade heads` as at a first deploy;
- the stand-ins of `api/local/` for Postmark, R2, Stripe and Sentry, so no real service is called.

The apps run with `APP_ENV=local`, because the stand-ins and the made-up settings of [support/env.sh](support/env.sh) are only accepted in local mode. Every other part runs as `docs/deploy.md` describes. The setup publishes six ports on 127.0.0.1: `PROOF_PORT` and the next five, or this worktree's `POD_PORT`+3 to +8, or 3103 to 3108.

The tests write their accounts and lots straight to the database, as the sample data does, because signing up needs an invite and an email. Every bid, log, page and email goes through the running apps.

## The auction proofs

| Test | REQ-17 | What it does | Expected |
| --- | --- | --- | --- |
| [rush](auctions/rush.py) | AC1 | 50 accounts send 200 bids, four each, in an auction's final second, through the load balancer | One winner with the highest accepted maximum, an extension for each accepted bid in the last 2 minutes, nothing accepted after the final end, late bids refused and a log that verifies |
| [restart](auctions/restart.py) | AC2 | Stops both API copies, both front ends and the worker 5 seconds before an auction's end, and starts them 10 seconds after it | One close, as soon as the app is back, and one email each to the winner, the seller and the other bidder |
| [seller](auctions/seller.py) | AC3 | The seller sends bids on their own lot straight to each API copy, with a valid session and CSRF token | Each is refused with "You can't bid on your own listing.", and nothing is added to the log |
| [tampered](auctions/tampered.py) | AC5 | Changes one bid's revealed maximum in the database of a closed auction, with the local-only `bin/tamper` command | The lot page's **Verify result**, in Chromium, and the separate verifier both fail, and both name bid 1 |

The expected values are in [auctions/expected.json](auctions/expected.json). Changing one on purpose makes its test fail, and the run exit 1 with the result file naming it. [support/test_run.py](support/test_run.py) does exactly that, and runs every proof on a fresh clone:

```
uv run --directory api pytest ../proof/support/test_run.py
```

## The payment proofs

REQ-17 AC4. Each sells a lot with one bid at its starting price, takes the buyer's card on the stand-in's payment page, then sends one `checkout.session.completed` event, signed with the webhook secret as Stripe signs it. The stand-in's own event goes to this computer's `API_HOST` and reaches nothing, so the order waits for the proof's, which is checked first.

| Test | What it does | Expected |
| --- | --- | --- |
| [repeated](payments/repeated.py) | Sends the same event three times, one after another, through the load balancer, for a $123.50 sale | Stored once, the order paid once, one payment email each to the buyer and the seller, and a fee of $6.18 (5%, the half cent rounded up) and $117.32 owed, adding up to the price on the order and in the seller's email |
| [together](payments/together.py) | Sends three copies at the same moment, to each API copy and through the load balancer, for a $200.10 sale | The same: once, with $10.01 and $190.09 |

The expected values are in [payments/expected.json](payments/expected.json). [payments/test_run.py](payments/test_run.py) runs both on a fresh clone, and breaks the fee on purpose to see the run fail and name it.

## The access proofs

REQ-17 AC6, REQ-16 and BUG-76.

| Test | What it does | Expected |
| --- | --- | --- |
| [cross_account](access/cross_account.py) | Gives one account a draft with a resized photo and an upload not yet checked, a live listing, a paid and rated order, a bid on another's lot, a watch and its own email settings. Then calls every endpoint of `api/openapi.json` with each of that account's IDs of the kind the endpoint takes (a draft and a live listing for each listing ID, its own lot and the lot it bid on for each lot) as another account, a visitor and a suspended account, follows both lots on the live connection `/ws`, and opens the pages of the front end that show them | Everything not public is refused, with 401, 403 or 404; every admin endpoint is refused; the public lot, its log, the profile and the receipt stay readable; no answer holds the account's email, the draft's title or description, its uploads or its resized copies' addresses, or the bid's maximum (D-19 b); no live message says where anyone stands, while the account's own says it leads; and the account's data reads the same afterwards |
| [reset_timing](access/reset_timing.py) | Asks for a reset link, in shuffled rounds, for emails with and without an account, healthy and while the database cannot write, the queue refuses jobs and the queue never replies. Times the answer, the next request, and the requests 1 to 6.6 seconds after | The same answer for both, and no measure telling them apart more than chance (Mann-Whitney, p at least 0.001). The medians and how often an email with an account took longer, with its 95% range, are printed, with the smallest lean the rounds can show: 16 rounds of each kind here show only a lean of 84% or more, the 65 on a host one of 67% or more |

[access/_probes.py](access/_probes.py) holds one probe for each endpoint of `api/openapi.json`, with what each kind of caller should get. An endpoint with no probe, or a probe with no endpoint, fails `cross_account` and is named, so a new endpoint cannot be missed. The same goes for the app's WebSocket routes, which `api/openapi.json` does not hold, and `_probes.py`'s `SOCKETS`; the run also checks that `api/openapi.json` matches the code under test. [access/test_run.py](access/test_run.py) checks that, and runs both on a fresh clone. [access/test_measures.py](access/test_measures.py) shows the timing check finds a 70% lean at a host's rounds, and [access/test_on_host.py](access/test_on_host.py) runs `on-host` against the proof setup with none of the app's settings.

`reset_timing` must also pass on the first real host before launch (BUG-76): [access/on-host](access/on-host) runs it there, as the launch checklist in [docs/deploy.md](../docs/deploy.md#launch-checklist) says. It needs only `DATABASE_URL` and the two addresses, never the app's secrets, and its addresses send no mail. Its faults turn the host's database read-only, with the database's own setting, and hold its queue, so it runs only while nobody else uses the host; it puts them back, and its first lines say how to if it stops part way. The worker stops while the database is read-only; the proof setup's is started again afterwards, as a host's must be.

## The load proofs

REQ-17 AC7 and AC8, REQ-16 AC4 and AC5. Each Python script plans its load and judges the answers; [k6](https://k6.io) sends it, with the scripts in [load/](../load), from the pinned `grafana/k6` image in a container on the setup's network, through the load balancer as browsers would. Each result names the machine it ran on, the share Docker gives the containers and k6's version. The setup and k6 share that machine.

| Test | What it does | Expected |
| --- | --- | --- |
| [close](load/close.py) | 1,000 watchers follow one auction on `/ws`, each signed in as one of the bidders and reading the lot again whenever a message changes its price, bid count or status, as a lot page with a bid form does; then 200 accounts, 15 bids each (under 20 a minute), send 50 bids a second for the 60 seconds before its end as it stood when the load started: 3,000 bids, each maximum one increment above the last. Then no more bids, and the watchers stay until the close. Ten watchers drop in the rush and reconnect 3 seconds later | Accepted bids and refusals counted apart, with both answer times; no server errors and none refused for bidding too fast; 95% of accepted bids answered within 500 ms (refusals reported only, D-19 a); the log holds every accepted bid once and the separate verifier passes it; an extension for each accepted bid; the final end 2 minutes after the last accepted bid and the close within 1 second of it; every update at every watcher that stayed within 1 second; and every watcher, the dropped ones too, ending with the sold price, bid count and end |
| [search](load/search.py) | Seeds the 100,000 listings of `python -m app.seed --load-test`, then 10 users search for 60 seconds: words, lot numbers, and words with a category, a price range, a sort, another view or page 2 | Every search answered with 200, each word finds lots and each lot number its lot, and 95% within 1 second |
| [pages](load/pages.py) | With those listings, 10 users load 13 main pages for 60 seconds: browse, a search, a category, closed lots, a lot with bids, a profile, verify and sign in, and signed in, my bids, watchlist, my listings, settings and sell | Every page answered with 200, without a redirect, and 95% of each page's loads within 2 seconds, timed until its HTML has come in full |

The targets are in [load/expected.json](load/expected.json). [load/test_measure.py](load/test_measure.py) checks the measures without a setup, in a second; [load/test_run.py](load/test_run.py) runs `proof/run load` on a fresh clone, and sets a search target no search can meet to see the run exit 1 with the miss in the result file. A page's time is the server's answer in full, not a browser's drawing of it.

## Results

Each run writes `results/<suite>/<UTC time>-<commit>.md`: the date, the commit (and any file changed since it), pass or fail, and each test's full output, every check with Pass or Fail and what was expected. Commit the file of the run you publish, whatever it says. A failure becomes a bug story; the app is not changed here.

The backup restore, rollback and deploy proofs are in [operations/](operations/README.md), with their own command, `proof/operations/run`. The web security scan is part of the founder's final review, not a proof (REQ-17 AC11, removed).
