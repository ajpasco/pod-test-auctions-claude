# BUG-87: A countdown is wrong if the device's clock changes while the page is open

Severity: medium
Category: prd
Workaround: reload the page.

Found by: .pod/reports/STR-15-review-20261220T161124Z.md, finding 1

- The correction to the device's clock is worked out once and kept for the whole visit (`web/components/countdown/server-clock.ts:8`). If the device corrects its own clock while the page is open, every countdown is off by that jump.
- If all three tries to read the server's time fail, countdowns stay behind by the time the page took to load.
- The server still decides when an auction ends, so no late bid is accepted.

Fix: work the correction out again when the device's clock jumps or the page comes back into view, and keep trying after a failed read. STR-29's live connection may be the natural place.
