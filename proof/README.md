# Proof tests

The published proof tests of REQ-17. Each one's script and results are published, failures included, and none may fail at launch (the launch checklist in [docs/deploy.md](../docs/deploy.md#launch-checklist)). They run before launch, not on every pull request.

## Run them

```
proof/run auctions              # every auction proof
proof/run auctions rush seller  # only those named
```

It needs Docker with Compose and Playwright's Chromium, which `bin/setup` installs. It runs `bin/setup --tools` first, for uv, Node.js 26 and both apps' packages, then builds the images from this commit, starts a fresh setup, runs each test, writes the result file and removes the setup. It exits 0 when every test passes and 1 when any fails. The result file's path prints last. The first build takes several minutes; a run takes about ten.

## The setup

[compose.yaml](compose.yaml) is a production-like setup for tests only, not a deploy setting:

- two API copies and two front ends (`next build`, then `next start`), behind one load balancer (nginx) that shares requests and WebSocket connections between the copies;
- one worker, with its closer loop and Procrastinate tasks;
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

## Results

Each run writes `results/auctions/<UTC time>-<commit>.md`: the date, the commit (and any file changed since it), pass or fail, and each test's full output, every check with Pass or Fail and what was expected. Commit the file of the run you publish, whatever it says. A failure becomes a bug story; the app is not changed here.

The other REQ-17 tests (payment events, cross-account probes, load, search, backup restore, rollback and the security scans) are not here yet.
