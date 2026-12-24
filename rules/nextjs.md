# Rules: Next.js

For everything under `web/`, and for `tools/verifier/`. Based on the Next.js project structure guide, the PRD and the founder's `idea/tech-spec.md`, cited here as "tech spec". Numbers in square brackets are the sources in `docs/spec.md`. A reviewer checks each rule against the diff.

## Layers and folders

1. `app/` holds routes only: `page`, `layout`, `template`, `loading`, `error`, `not-found`, `global-error`, `default` and `route` files, and metadata files such as icons. Shared code lives in `components/` and `lib/` [30].
2. Routes are grouped by area: `(public)`, `(account)`, `(sell)` and `admin` [30]. The lot dialog is the intercepted route `(public)/@dialog/(.)lots/[lot]`, and `(public)/lots/[lot]` is the lot's own address (REQ-14 AC4) [54].
3. Every call to the API goes through `lib/api/`, which holds one wrapper module for each resource. `lib/api/generated/` is made from `api/openapi.json` and never edited by hand [19].
4. Pages are server components by default. Use `'use client'` only where a component needs state, events or the live connection (tech spec, rule 3) [56].
5. The live connection lives only in `lib/live.ts` (REQ-5).
6. No business rules in the front end. Prices, minimum bids, end times and permissions come from the API. The one exception is `lib/verify/`, which holds the price rule and the increment table so the verify page can recompute a result (REQ-10 AC4). The bid form's plus and minus buttons use that table (REQ-3 AC8).
7. `lib/verify/` imports nothing outside itself and uses only Web Crypto, so `tools/verifier/` runs the same files under Node (REQ-10 AC5).
8. All writes go to the API. No Server Actions: `'use server'` appears nowhere (REQ-16 AC1) [31].
9. Pages render for each request. No `'use cache'`, `unstable_cache` or `revalidate` export, so a second copy of the front end shares nothing with the first [31][33].
10. `proxy.ts` only passes `/api` calls to the API and sets security headers. It makes no access decision: the API does (REQ-16 AC1) [32].

## Naming

11. Files in `components/` and `lib/` are `kebab-case`, as the Next.js docs name theirs (`like-button.tsx`) [56]. A component's own styles sit beside it in `<name>.module.css` [57]. Route folders are lowercase words joined by hyphens, because each becomes part of a web address (REQ-14 AC4). Next.js's own folder syntax is exempt: `(group)`, `[param]`, `@slot` and the `(.)`, `(..)` and `(...)` prefixes [30][54].

## Data and display

12. Money arrives in cents. Format money, times and time left only in `lib/format.ts` (REQ-13, REQ-26).
13. Every colour, font, type size, radius and shadow is a variable in `styles/tokens.css`, with light and dark values. Other CSS uses the variables (REQ-14 AC6, AC8). The root layout loads Geist from `styles/fonts/` with `next/font/local` and its `variable` option, and the font token uses that variable [55].
14. Read environment variables only in `lib/env.ts`, and in `next.config.ts` and `playwright.config.ts` for their own settings. `lib/env.ts` imports `server-only` [56]. No `NEXT_PUBLIC_` names, so one build serves staging and production [31]. The browser gets three values and no others: `API_HOST`, `SENTRY_DSN_WEB` and `RELEASE_COMMIT`. The root layout writes them as `data-` attributes on `<html>`, and only `lib/public-env.ts` reads them (REQ-16 AC3).
15. Photos are the resized copies the API names, shown with `<img>`. `next/image` is not used (REQ-2).
16. Every icon button has an accessible name, and no status is shown by colour alone (REQ-14 AC7).
17. `Sentry.init` is called only in `instrumentation-client.ts` and in the server files that `instrumentation.ts` loads, with the `dataCollection` settings in `docs/spec.md` (REQ-16 AC9) [39][50]. A link token is only ever a query value in an address, never part of its path, because those settings drop query values.

## Errors

18. An API error shows the API's own message beside the field it names. A failed call, or no answer in 10 seconds, shows the shared message from `lib/messages.ts` and keeps what the user typed (REQ-12 AC1).
19. A bid shows a receipt only after the API accepts it. A retry sends the same client token (REQ-12 AC2, REQ-3 AC13). A refused bid shows `components/report-refusal/` when the API's answer carries `support_email`, and only then: never beside the shared message of rule 18, and never with the maximum in the report (REQ-18).

## Tests

20. Unit tests for `lib/` live in `web/tests/` and run with Node's test runner. Browser tests live in `web/e2e/` and run with Playwright in the engine `PLAYWRIGHT_BROWSER` names, Chromium by default [35].
21. The cases in `tests/vectors/` run in both Node's test runner and pytest, so the two copies of the price rule cannot drift apart (tech spec, "How the hard parts work"). A change to the price rule, the increment table, fingerprints or seals changes a vector in the same pull request. The founder's sample, `tests/vectors/sample-1268.json`, must give all 19 of its `hash` and `code` values in both (REQ-19 AC3).
22. Stop only the servers you started, by process id. Never stop programs by name: other worktrees run the same ones.

## Live data, lists and logs

23. A component that shows a lot's price, bid count, status or time left reads them through `withLive` from `lib/live.ts`, and marks the price as the last known one while the connection is down (REQ-5 AC1, AC2, REQ-21). A list of lots shows 24 a page with `components/pager/` (REQ-6 AC4, REQ-21, REQ-25).
24. The categories are one constant, checked against the generated type of the API's answers. The Sell form and the category chips read it, and no component keeps a list of its own (REQ-28 AC6).
25. The front end's server writes its log lines only through `lib/log.ts`, which adds the signed-in user's ID, drops an address's query and replaces text shaped like an email address with "[email]" (REQ-16 AC9).

Reviewers check rules 2, 4, 6, 10, 16, 18, 19, 20, 21 and 23 to 25, and the last sentence of rule 17.

## Enforced by CI

- ESLint with the Next.js config in `web/eslint.config.mjs`, `npm run lint` [30]. Its accessibility rules cover part of rule 16. Its `@next/next/no-img-element` rule is turned off, because rule 15 asks for `<img>`.
- TypeScript in strict mode, `npm run typecheck` (`tsc --noEmit`).
- npm audit at high severity, `npm audit --audit-level=high` (REQ-16 AC3).
- The contract check in `checks/types`: `lib/api/generated/` must match what Hey API makes from `api/openapi.json` (rule 3).
- The build, `next build`, which fails when browser code imports `lib/env.ts` (rule 14).
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - a file in `app/` is not one of the route files in rule 1 (rule 1);
  - `fetch(` appears in `app/`, `components/` or `lib/` outside `lib/api/` (rule 3);
  - `new WebSocket(` appears outside `lib/live.ts` (rule 5);
  - a file in `lib/verify/` imports from outside `lib/verify/` (rule 7);
  - `'use server'`, `'use cache'`, `unstable_cache` or `export const revalidate` appears (rules 8 and 9);
  - a file in `components/` or `lib/`, or a route folder in `app/`, has a name that is not `kebab-case` once any `(group)`, `[param]`, `@slot` or `(.)`, `(..)`, `(...)` syntax is set aside, or a `.css` file in `components/` does not end `.module.css` (rule 11);
  - `Intl.NumberFormat`, `Intl.DateTimeFormat`, `toLocaleString(` or `toFixed(` appears outside `lib/format.ts` (rule 12);
  - outside `styles/tokens.css`, a hex colour, `rgb(` or `hsl(` appears, or a `font-family:`, `font-size:`, `border-radius:` or `box-shadow:` value is anything but a variable, `inherit`, `0` or `none` (rule 13);
  - `process.env` appears outside `lib/env.ts`, `next.config.ts` and `playwright.config.ts`, `NEXT_PUBLIC_` appears anywhere, `lib/env.ts` lacks `import 'server-only'`, or `documentElement.dataset` appears outside `lib/public-env.ts` (rule 14);
  - `next/image` is imported (rule 15);
  - `Sentry.init(` appears outside `instrumentation-client.ts`, `instrumentation.ts` and `sentry.*.config.ts` (rule 17).
- A test raises an error on a request that carries a cookie, a password and a link token, and fails if any of them is in the Sentry event (rule 17).
- Playwright's Chromium run in `checks/test` (rule 20).
