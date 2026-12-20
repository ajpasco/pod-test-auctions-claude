# BUG-89: Live auctions is blank, not showing placeholders, while the whole API is slow

Severity: low
Category: prd

Found by: .pod/reports/STR-15-qa-20261220T161452Z.md, defect 2

- With every API answer delayed by 2 seconds, `/` is blank for about 2 seconds and then shows the cards. The placeholder cards never show. The header's session call seems to hold the page back; that cause is not proven.
- Placeholders do show when only the catalog is slow, and on **Next**.

Fix: send the page's frame and placeholder cards before the session call answers.
