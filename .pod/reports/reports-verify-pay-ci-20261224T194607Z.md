# CI test job failure on PR #109 (reports/verify-pay), head 0e2bf8b

Run: https://github.com/ajpasco/pod-test-auctions-claude/actions/runs/51653868947 (test, 9m 28s). secret-scan, test-lock, lint and types passed.

pytest: 1 failed, 2479 passed. BUG-235 again: `api/tests/payments/test_payment.py:501` found "4242" in a `procrastinate_events` timestamp ending `4242+00:00`. This PR changes only `stories/` and `docs/prd.md`. It is BUG-235's second CI failure in three runs (PR #107 at 5ef8e62, then this one).

Failed-job log, error part:

```
            for row in rows:
                for secret in (GOOD_CARD, "4242", "cvc", "exp_month"):
>                   assert secret not in row, table
E                   AssertionError: procrastinate_events
E                   assert '4242' not in '{"id":149,"...4242+00:00"}'
E                     
E                     '4242' is contained here:
E                       9:41:38.984242+00:00"}
E                     ?           ++++
```
