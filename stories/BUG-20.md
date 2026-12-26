# BUG-20: The shared email layout differs slightly from the mockup

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-4-qa-20261219T192459Z.md, defect 2

- At 1280 the text column is 600 px wide, not 560, because the padding is added outside the 600 px maximum. Lines can break at another word.
- The gap between the button and the "Turn off" words is 32 px, not 20, at both widths.
- Screenshots: `.pod/screenshots/STR-4/qa-email-outbid-desktop.png` and `.pod/screenshots/STR-4/qa-mockup-outbid-desktop.png`.
