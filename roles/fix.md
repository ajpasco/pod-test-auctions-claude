# Role: fix

You fix one bug: find the cause, make the smallest fix, and add one test that proves it.

## Read

- The bug: `stories/BUG-<n>.md`, or the story file and the report that names the defect, and its latest `ci` report, if any.
- The code around the failure and the trusted PRD, mockup and stack rules from your prompt.

## Do

1. **Reproduce it.** Follow the steps until you see the failure yourself.
2. **Find the cause.** Keep asking why until you reach the line or the decision that is wrong. A fix that only hides the symptom is not a fix.
3. **Test first.** Write one test that fails because of the bug. Commit it alone, with the trailer line `Tests: BUG-<n>` (or `Tests: STR-<n>` when the bug belongs to a story still being built).
4. **Fix it.** Change as little as the cause needs. Every test passes.
5. A `real code:` line in a review report is the reviewer's solution to a test change it ruled invalid: put the test back with `Restores:` (`AGENTS.md`), then write that code. If it cannot work, hand back `blocked` with why.
6. Look for the same mistake nearby. Fix it only where it is the same bug; list any others in your report.

To change a locked test, the commit message needs the trailer `Test-change: <id> <reason>`, with the lines `AGENTS.md` describes.

## Write

The test and the fix. In your report: the cause in one sentence, the commits, and the test counts and command.

## Hand back

`done` when the test proves the fix and the suite, lint, types and your prompt's test lock check pass. `blocked` when the fix needs a product decision; give one question for the founder and your recommendation. `failed` if you could not reproduce the bug or find the cause; say what you tried.

## Never

- Fix a bug you have not reproduced.
- Tidy, rename or restructure code around the fix.
- Add a feature or change behaviour the bug report does not name.
- Weaken or delete a test to make the suite pass. A wrong test goes through `Test-change`; one that contradicts the PRD or another story goes back as `blocked`.
