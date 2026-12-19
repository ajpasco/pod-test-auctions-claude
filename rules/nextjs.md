# Rules: Next.js

For everything under `web/`, and for `tools/verifier/`. Based on the Next.js project structure guide and the PRD. Numbers in square brackets are the sources in `docs/spec.md`. A reviewer checks each rule against the diff.

## Layers and folders

1. `app/` holds routes only: `page`, `layout`, `loading`, `error`, `not-found`, `global-error`, `default` and `route` files, and metadata files such as icons. Shared code lives in `components/` and `lib/` [30].
2. Routes are grouped by area: `(public)`, `(account)`, `(sell)` and `admin` [30].
3. Every call to the API goes through `lib/api/`. `lib/api/generated/` is made from `api/openapi.json` and never edited by hand [19].
4. Pages are server components by default. Use `'use client'` only where a component needs state, events or the live connection.
5. The live connection lives only in `lib/live.ts` (REQ-5).
6. No business rules in the front end. Prices, minimum bids, end times and permissions come from the API. The one exception is `lib/verify/`, which holds the price rule and the increment table so the verify page can recompute a result (REQ-10 AC4). The bid form's plus and minus buttons use that table (REQ-3 AC8).
7. `lib/verify/` imports nothing outside itself and uses only Web Crypto, so `tools/verifier/` runs the same files under Node (REQ-10 AC5).
8. All writes go to the API. No Server Actions: `'use server'` appears nowhere (REQ-16 AC1) [31].
9. Pages render for each request. No `'use cache'`, `unstable_cache` or `revalidate` export, so a second copy of the front end shares nothing with the first [31][33].
10. `proxy.ts` only passes `/api` calls to the API and sets security headers. It makes no access decision: the API does (REQ-16 AC1) [32].

## Naming

11. Components are `PascalCase.tsx`, each with its `PascalCase.module.css`. Files in `lib/` are `kebab-case.ts`. Route folders are `kebab-case`.

## Data and display

12. Money arrives in cents. Format money, times and time left only in `lib/format.ts` (REQ-13).
13. Every colour, font, type size, radius and shadow is a variable in `styles/tokens.css`, with light and dark values. Other CSS uses the variables (REQ-14 AC6, AC8).
14. Read environment variables only in `lib/env.ts`, and in `next.config.ts` and `playwright.config.ts` for their own settings. No `NEXT_PUBLIC_` names, so one build serves staging and production [31].
15. Photos are the resized copies the API names, shown with `<img>`. `next/image` is not used (REQ-2).
16. Every icon button has an accessible name, and no status is shown by colour alone (REQ-14 AC7).

## Errors

17. An API error shows the API's own message beside the field it names. A failed call, or no answer in 10 seconds, shows the shared message from `lib/messages.ts` and keeps what the user typed (REQ-12 AC1).
18. A bid shows a receipt only after the API accepts it. A retry sends the same client token (REQ-12 AC2, REQ-3 AC13).

## Tests

19. Unit tests for `lib/` live in `web/tests/` and run with Node's test runner. Browser tests live in `web/e2e/` and run with Playwright in the engine `PLAYWRIGHT_BROWSER` names, Chromium by default [35].
20. The cases in `tests/vectors/` run in both Node's test runner and pytest. A change to the price rule, the increment table, fingerprints or seals changes a vector in the same pull request.

Reviewers check rules 2, 4, 6, 10, 16, 17, 18, 19 and 20.

## Enforced by CI

- ESLint with the Next.js config in `web/eslint.config.mjs`, `npm run lint` [30]. Its accessibility rules cover part of rule 16. Its `@next/next/no-img-element` rule is turned off, because rule 15 asks for `<img>`.
- TypeScript in strict mode, `npm run typecheck` (`tsc --noEmit`).
- npm audit at high severity, `npm audit --audit-level=high` (REQ-16 AC3).
- The contract check in `checks/types`: `lib/api/generated/` must match what Hey API makes from `api/openapi.json` (rule 3).
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - a file in `app/` is not one of the route files in rule 1 (rule 1);
  - `fetch(` appears in `app/`, `components/` or `lib/` outside `lib/api/` (rule 3);
  - `new WebSocket(` appears outside `lib/live.ts` (rule 5);
  - a file in `lib/verify/` imports from outside `lib/verify/` (rule 7);
  - `'use server'`, `'use cache'`, `unstable_cache` or `export const revalidate` appears (rules 8 and 9);
  - a file or folder name breaks rule 11;
  - `Intl.NumberFormat`, `Intl.DateTimeFormat`, `toLocaleString(` or `toFixed(` appears outside `lib/format.ts` (rule 12);
  - a hex colour, `rgb(`, `hsl(`, `font-family:` or `box-shadow:` value that is not a variable appears outside `styles/tokens.css` (rule 13);
  - `process.env` appears outside `lib/env.ts`, `next.config.ts` and `playwright.config.ts`, or `NEXT_PUBLIC_` appears anywhere (rule 14);
  - `next/image` is imported (rule 15).
- Playwright's Chromium run in `checks/test` (rule 19).
