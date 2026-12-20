# BUG-56: Losing the whole connection during a photo upload replaces Sell with the browser's offline page

Severity: medium
Category: core-flow
Workaround: reopen Sell when online, remove the stuck photo and add it again.

Found by: .pod/reports/STR-10-qa-20261220T024736Z.md, defect 1

- Steps: on Sell, add a photo, start a second, then lose the whole connection during its upload. QA simulated this in Playwright.
- Expected: "That didn't go through. Try again.", and the other photos stay.
- Actual: the browser's offline page replaces Sell. Reopened, the first photo is there, but the second says "Adding photo 2" with no message.
- When only the storage upload fails, the message shows as it should.
- Likely cause: `router.refresh()` after a failed add, in `web/components/photo-picker/photo-picker.tsx`.

Fix: after a failed add, show the message without reloading the page's data from the server.
