# BUG-87: A countdown is wrong if the device's clock changes while the page is open

Severity: medium
Category: prd
Workaround: reload the page.

Found by: .pod/reports/STR-15-review-20261220T161124Z.md, finding 1

- The correction to the device's clock is worked out once and kept for the whole visit (`web/components/countdown/server-clock.ts:8`). If the device corrects its own clock while the page is open, every countdown is off by that jump.
- If all three tries to read the server's time fail, countdowns stay behind by the time the page took to load.
- On My listings the countdown starts from the front end server's clock, while the start page starts from the database's (`web/lib/api/my-listings.ts:22`; .pod/reports/STR-21-review-20261220T173852Z.md, finding 4). It is wrong only if those clocks differ and the API's answer is slow or fails. Low on its own.
- The server still decides when an auction ends, so no late bid is accepted.

Fix: work the correction out again when the device's clock jumps or the page comes back into view, and keep trying after a failed read. STR-29's live connection may be the natural place.

Points 1 and 2 fixed by STR-60 (`web/components/countdown/server-clock.ts` measures against `performance.now()`, asks again on a clock jump or when the page is shown again, and retries after failed reads). Point 3 (`web/lib/api/my-listings.ts:22`) is still open.

Added by the batch 10 review (`.pod/reports/restyle-batch-review-20261224T113347Z.md`, finding 6): countdowns now run on `performance.now()`, which stops during sleep on some devices. After a wake every countdown shows the sleep's length as extra time until a server read succeeds; with the network not back, three reads fail and the next try is 5 s later, with no backoff; a slow read can replace a good one. Fix with point 3: on a jump, move the offset by the jump at once, then confirm with the server.
