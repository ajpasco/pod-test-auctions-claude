# STR-60: Time left with seconds under a day
Requirements: REQ-26, REQ-13
Visible: yes
Product: yes
Files: web/lib/format.ts, web/tests/format.test.ts, web/components/countdown/**, web/styles/tokens.css, web/e2e/countdown.spec.ts
## What
- Time left reads `2d 4h` for a day or more, `02h 25m 37s` under a day, `12m 30s` under an hour and `45s` under a minute, as on the [browse page](../docs/mockup.html#b-browse) and the [lot](../docs/mockup.html#b-lot).
- Every countdown under a day visibly changes each second: cards, the banner, the lot, the bid review, the receipt, Watchlist, My bids and My listings.
- Digits keep a fixed width and stay on one line at 390 pixels, so the text neither shifts nor wraps as it ticks.
## Out of scope
Changing how countdowns follow the server's clock or turn red, which stay as they are.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 2 days 4 hours 10 minutes | works | `2d 4h` |
| Exactly 24 hours | edge | `1d 0h` |
| 2 hours 25 minutes 37 seconds | works | `02h 25m 37s` |
| Exactly 1 hour | edge | `01h 00m 00s` |
| 12 minutes 30 seconds | works | `12m 30s` |
| 45 seconds | works | `45s` |
| A lot ending in 3 hours, on each of the eight places | works | The seconds change every second |
| 390 pixels wide, a card ticking from `10h 00m 00s` to `09h 59m 59s` | edge | One line, and the text's width does not change |
| The device's clock is an hour wrong | edge | The countdown still follows the server's |
| Under 15 minutes | edge | Still red, and the lighter red on the banner |
## Notes
Needs STR-2 and STR-29.
`formatTimeLeft` in `lib/format.ts` is the one place that writes time left.
Open bugs this story fixes: BUG-87. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
