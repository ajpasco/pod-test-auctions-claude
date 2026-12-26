# Proof tests

The published proof tests of REQ-17. Each one's script and results are published, failures included, and none may fail at launch (the launch checklist in [docs/deploy.md](../docs/deploy.md#launch-checklist)). They run before launch, not on every pull request.

## Run them

```
proof/run auctions              # every auction proof
proof/run auctions rush seller  # only those named
proof/run payments              # the repeated payment event
proof/run access                # the cross-account probes and the reset timing probe
```

It needs Docker with Compose and Playwright's Chromium, which `bin/setup` installs. It runs `bin/setup --tools` first, for uv, Node.js 26 and both apps' packages, then builds the images from this commit, starts a fresh setup, runs each test, writes the result file and removes the setup. It exits 0 when every test passes and 1 when any fails. The result file's path prints last. The first build takes several minutes; the auction run takes about ten, the payment run about six and the access run about twenty.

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
| [cross_account](access/cross_account.py) | Gives one account a draft with a resized photo and an upload not yet checked, a live listing, a paid and rated order, a bid, a watch and its own email settings. Then calls every endpoint of `api/openapi.json` with that account's IDs as another account, a visitor and a suspended account, and opens the pages of the front end that show them | Everything not public is refused, with 401, 403 or 404; every admin endpoint is refused; the public lot, its log, the profile and the receipt stay readable; no answer holds the account's email, the draft's title or description, its uploads or its resized copies' addresses, or the bid's maximum (D-19 b); and the account's data reads the same afterwards |
| [reset_timing](access/reset_timing.py) | Asks for a reset link, in shuffled rounds, for emails with and without an account, healthy and while the database cannot write, the queue refuses jobs and the queue never replies. Times the answer, the next request, and the requests 1 to 6.6 seconds after | The same answer for both, and no measure telling them apart more than chance (Mann-Whitney, p at least 0.001). The medians are printed |

[access/_probes.py](access/_probes.py) holds one probe for each endpoint of `api/openapi.json`, with what each kind of caller should get. An endpoint with no probe, or a probe with no endpoint, fails `cross_account` and is named, so a new endpoint cannot be missed; the run also checks that `api/openapi.json` matches the code under test. [access/test_run.py](access/test_run.py) checks that, and runs both on a fresh clone.

`reset_timing` must also pass on the first real host before launch (BUG-76): [access/on-host](access/on-host) runs it there, as the launch checklist in [docs/deploy.md](../docs/deploy.md#launch-checklist) says. Its faults turn the host's database read-only and hold its queue, so it runs only while nobody else uses the host. The worker stops while the database is read-only; the proof setup's is started again afterwards, as a host's must be.

## Results

Each run writes `results/<suite>/<UTC time>-<commit>.md`: the date, the commit (and any file changed since it), pass or fail, and each test's full output, every check with Pass or Fail and what was expected. Commit the file of the run you publish, whatever it says. A failure becomes a bug story; the app is not changed here.

The other REQ-17 tests (load, search, backup restore, rollback and the security scans) are not here yet.
