# Lotline bid log verifier

Checks a Lotline auction's saved bid log on your own computer. It runs the same checks as the
**Verify result** page, so you need not trust Lotline's server to know whether a result is honest.
It needs no account, no network and no install: only [Node.js](https://nodejs.org/) 22.18 or later.

## Use it

1. On a lot, select **Save log**. That downloads the log as a JSON file, such as `lotline-1254.json`.
2. From this repository's top folder, run:

   ```
   node tools/verifier/verify.mjs lotline-1254.json
   ```

   Or from this folder, `node verify.mjs auction-log.json`.

It prints each check with Pass or Fail, then the winner and price, or the entry where a check failed.

| Exit code | Means |
| --- | --- |
| 0 | Every check passed. |
| 1 | A check failed. The log and the recorded result disagree. |
| 2 | The file is missing, is not JSON, or is not a Lotline bid log. |

## What it checks

For a sold or unsold lot, it runs all five checks of the page:

- **Entries are unbroken and in order.** Each entry's fingerprint is the SHA-256 of the previous
  fingerprint (64 lowercase hex characters, 64 zeros for the first) followed directly by the
  canonical JSON (sorted keys, no spaces) of `{lot, seq, kind, data}`. Each entry names the file's
  lot, each bid carries its receipt code (bid number, hyphen, first 12 characters of its fingerprint),
  and the file's `start` is the opened entry's.
- **Maximums match their seals.** A seal is the SHA-256 of the maximum in cents, a colon and its salt.
- **The rules give the same winner and price** as the closed entry and the file's `winner` and
  `price`.
- **No bids after the end**, none before the opening, bid times never go back, every bid in the last
  two minutes moves the end, and every bid is at least the lowest maximum allowed when it came.
- **No bids from the seller.**

For an unsold lot it prints, as the page shows, only the two a log with no bids can fail:
**Entries are unbroken and in order** and **The rules give no winner**, then "No bids, so there is
no winner or price." Any other check that fails is printed too.

While a lot is live or scheduled, or once it is cancelled, the maximums are still sealed. Then it
checks only the entries, and claims no result.

## The code

`verify.mjs` reads the file and prints. The checks are `web/lib/verify/`, the same files the page
runs in the browser, written in TypeScript that Node runs as it is. Prices are written by
`web/lib/format.ts`, as the page writes them. To copy the verifier, copy `tools/verifier/`,
`web/lib/verify/` and `web/lib/format.ts`, and keep them where they are relative to each other.

MIT licensed: see [LICENSE](LICENSE).
