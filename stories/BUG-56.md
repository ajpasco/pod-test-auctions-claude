# BUG-56: Losing the whole connection during a photo upload replaces Sell with the browser's offline page

Severity: medium
Category: core-flow
Workaround: reopen Sell when online, remove the stuck photo and add it again.

Found by: .pod/reports/STR-10-qa-20261220T024736Z.md, defect 1, and .pod/reports/STR-10-review-20261220T025924Z.md, finding 2

- Steps: on Sell, add a photo, start a second, then lose the whole connection during its upload. QA simulated this in Playwright.
- Expected: "That didn't go through. Try again.", and the other photos stay.
- Actual: the browser's offline page replaces Sell. Reopened, the first photo is there, but the second says "Adding photo 2" with no message.
- When only the storage upload fails, the message shows as it should.
- Cause: `router.refresh()` runs even when the add failed (`web/components/photo-picker/photo-picker.tsx:97`).
- Also, read from the code and not run: while offline, the clean-up call at line 78 fails too and its result is ignored. The photo's row stays in the draft, comes back as "Adding photo N", and holds one of the 8 places for at least 20 minutes.

Fix: skip the refresh after a failed add, and try the removal again once the connection is back.
