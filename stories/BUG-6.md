# BUG-6: The rules check is looser than the written rules

Severity: medium
Category: test

Found by: .pod/reports/STR-0-review-20261219T180904Z.md, finding 1

- `bin/rules.py` allows any `*.module.css` file in `web/app/`, where rule 1 of `rules/nextjs.md` allows only route and metadata files. The start page's `page.module.css` breaks that rule and passes.
- It allows `process.env` in `openapi-ts.config.ts`, `tests/` and `e2e/`, and `documentElement.dataset` in `e2e/` (rule 14).
- It allows `new WebSocket(` in `tests/` and `e2e/` (rule 5).

Fix: move the page's styles into a component and remove the `app/` exception. The founder decides whether the test and generator exceptions go into the rules file or are removed.

Also, from .pod/reports/STR-3-review-20261219T204008Z.md, finding 1: `web/app/(account)/sign-in/page.module.css` is a second stylesheet in `web/app/`. Move its styles in the same fix.

Also, from .pod/reports/STR-7-review-20261219T224818Z.md, finding 5: `web/app/(account)/join/page.tsx:13` imports the sign-in page's stylesheet, where rule 1 puts shared code in `components/`. Move it in the same fix.

Also, from .pod/reports/members-batch-review-20261220T000604Z.md, finding 8: `web/app/(account)/join/page.module.css` is a third stylesheet in `web/app/`, STR-8 added styles to `web/app/(public)/page.module.css`, and `web/components/admin-header/admin-header.tsx:3` borrows the site header's stylesheet. Rules 1 and 11 of `rules/nextjs.md` cover these.

Also, from .pod/reports/STR-5-review-20261220T023431Z.md, finding 4: the forgot-password and reset-password pages import the sign-in page's stylesheet too.

Also, from .pod/reports/selling-batch-review-20261220T115427Z.md, finding 1: `web/app/(sell)/sell/page.module.css` is a fourth stylesheet in `web/app/`. Move its four lines into a component in the same fix.
