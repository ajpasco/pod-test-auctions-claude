# BUG-46: The confirmed message sits 16 pixels too low on the browse page

Severity: low
Category: visual
Status: fixed

Found by: .pod/reports/STR-8-qa-20261219T233416Z.md, defect 1

- Steps: join, then open the emailed link.
- Expected: the message 26 pixels below the header, or 16 on a phone, as in the mockup's `b-browse`.
- Actual: 42 and 32 pixels.

Fix: remove the extra space above the message.
