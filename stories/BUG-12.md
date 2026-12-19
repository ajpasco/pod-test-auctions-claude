# BUG-12: The error page has no margin

Severity: low
Category: visual

Found by: .pod/reports/STR-0-qa-20261219T181512Z.md, defect 3

- Steps: make the API fail, then open `/` at 1280.
- Expected: the page's normal margins. The mockup does not draw this page.
- Actual: "That didn't go through. Try again." touches the top and left edges, with no header. See `.pod/screenshots/STR-0/qa-error-page-desktop.png`.
- The STR-2 review read the code and says STR-2 fixes the margin. The page still has no header.
