import assert from "node:assert/strict";
import { test } from "node:test";

import { logLine } from "../lib/log.ts";

// BUG-406 (STR-87): masking email-shaped text takes time in line with the text's length, so a
// long path in a line cannot hold the web server (REQ-16 AC9).

const letters = "a".repeat(100_000);

test('a line holding 100,000 letters with no "@" is written at once', () => {
  // Real time is what this checks. The pattern that retries each position takes minutes on this
  // text; once each run is tried once, a few milliseconds.
  const started = performance.now();
  const entry = JSON.parse(
    logLine("error", ["failed"], { path: `/${letters}` }),
  );
  const elapsed = performance.now() - started;
  assert.equal(entry.path, `/${letters}`);
  assert.ok(elapsed < 1000, `logLine took ${Math.round(elapsed)}ms`);
});

test("an email after a long run of letters is still masked", () => {
  const entry = JSON.parse(logLine("error", [`/${letters}/qa16@example.com`]));
  assert.equal(entry.message, `/${letters}/[email]`);
  const joined = JSON.parse(logLine("error", [`/${letters}qa16@example.com`]));
  assert.equal(joined.message, "/[email]");
});
