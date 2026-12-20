# BUG-66: In the week before the autumn clock change, the 7 day start test misses one kind of mistake

Severity: low
Category: test

Found by: .pod/reports/BUG-60-review-20261220T041845Z.md, finding A

- With BUG-60's wider margin, `web/e2e/sell-form.spec.ts:359` no longer catches a form that uses today's clock offset for a later day, in the week before the autumn change. The app does not have this mistake.
- The preview test catches it in the 2 days before either change, and the exact 7 day check in the week before the March change.

Fix: test the form's time conversion with fixed dates on both sides of a clock change.
