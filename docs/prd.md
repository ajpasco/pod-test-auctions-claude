# PRD

## Founder's words

2026-12-19, opening message:

> start pod-works. My PRD, tech spec and mockup spec are in idea/: idea/prd.md, idea/tech-spec.md and idea/mockup-spec.md, with a sample lot record in idea/lotline-1268.json. Build the app they describe. No host: ignore Render in the tech spec; build it to production standards and I will handle deployment.

**The founder's files**

- `idea/prd.md`: product requirements.
- `idea/tech-spec.md`: the founder's technical picks. It names tier Medium and the stack Next.js front end, FastAPI (Python) API, PostgreSQL. Its Render choices are dropped by the message above.
- `idea/mockup-spec.md`: the founder's mockups for the bidder screens, with their colours, font and layout. There are no preview images, and its live link needs a ChatGPT sign-in: match its text.
- `idea/lotline-1268.json`: a sample lot record.

**Name:** Lotline, from the title of `idea/mockup-spec.md`.

**Host:** none. The founder handles deployment.

2026-12-19, asked whether every auction should use one fixed bid-increment table, extended to fit the mockup spec ($0.50 below $10, $1 from $10, $5 from $100, $10 from $500, $25 from $1,000, $100 from $10,000, $500 from $100,000):

> Yes, use your table. I have no preview images; match the text of the mockup spec.

This table replaces the one in `idea/prd.md` REQ-3 AC2 and any per-lot increment in `idea/mockup-spec.md`.

2026-12-19, asked "Do you approve the PRD and the mockup?", after seeing the choices to confirm, including that invited addresses are erased from the admin log once the invite is used or expires:

> I approve the PRD and the mockup.

2026-12-19, asked "Which architecture tier and stack do you choose?", after seeing Medium recommended, the two tiers and the spec's assumptions:

> Use what my tech spec says. Tier: Medium, the recommended one.

The stack is the one in `idea/tech-spec.md`: Next.js front end, FastAPI (Python) API, PostgreSQL. The host stays none, from the opening message.

2026-12-19, asked whether to supply the founder-only settings now or later:

> later

2026-12-19, asked "Does this look right, and are you ready for the next step?", after seeing the engineering section, its new assumptions and what was left. The question said a yes also accepts one exception to REQ-16 AC7, that Procrastinate's own database changes are undone by restoring a backup, and restores the dropped sentence of `idea/tech-spec.md`'s FastAPI rule 14:

> Yes. I approve the technical plan.

2026-12-19, asked how to build, how many stories at once, how to follow the build, where the full test suite runs, and whether to set custom bug severity rules:

> Graph.

> Two.

> build straight through

> GitHub.

> no

2026-12-19, asked "Do you approve this story order? Say build when you're ready.", after seeing the order of STR-0 to STR-57 in 32 steps and the open findings:

> I approve this story order. Build.

2026-12-20, after merging batch 2 and the kit upgrade into `main`, before batch 3:

> I updated pod-works between batches; the upgrade is merged into main. Before the next batch, please change the plan for the 46 stories not yet built: redo only their Needs and Files lines under the new stories rule (Needs = code it calls or tables it reads, never journey order), keep everything else in each story unchanged, and from now on build four at once.

The 46 stories are STR-5, STR-10, STR-11, STR-14 to STR-39 and STR-41 to STR-57. The other 12 are built, and their files stay as they are. In each of the 46, only the `Files:` line and the `Needs` line under `## Notes` may change: no story is added, removed, renumbered or reworded.

A story that only wants rows another feature makes seeds them itself and does not need that story, as STR-46 does for the sample orders behind its ratings. `./run-role --steps 4` accepts the new lines.

2026-12-20, asked "Does this look right, and are you ready for the next step?", after seeing the new order of the 46 stories in 18 steps, the estimates and the open findings:

> Yes, that looks right. Four at once.

2026-12-20, at the batch 2 stop, asked whether to keep the limit STR-8 added, 5 new confirmation links an hour for each account:

> Keep the limit, as you recommend.

REQ-1 AC3 now names it.

2026-12-20, at the batch 3 stop, asked whether to accept that the resized copies of a draft's photos open for anyone with their exact address:

> Yes, I accept it, as you recommend. Add the exception to the PRD when you plan the next batch.

REQ-2 AC4 now names it.

Asked whether to accept what the BUG-72 fix costs, a half-second wait on every reset request with no limit by address:

> Yes, I accept them for now, as you recommend, with the limit and the timing check due before the first release.

BUG-77 holds both.

Asked whether to keep the limit STR-5 added, 5 reset links an hour for each account:

> Keep it, as you recommend, and add it to the PRD in batch 4 planning.

REQ-1 AC4 now names it.

Asked whether to accept that a saved new password can look like a failure when the answer is lost:

> Yes, accept it for now, as you recommend, and fix it together with BUG-36.

Asked whether to name the two link checks in rule 19 of `rules/fastapi.md`:

> Yes, I approve adding these two endpoints to rule 19, as you recommend.

Asked whether to fix BUG-73, the slow sample data, first in batch 4:

> Yes, fix BUG-73 first in batch 4, as you recommend. Keep the story order otherwise.

Asked whether to add the rule "Stop only the servers you started, by process id. Never stop programs by name: other worktrees run the same ones." to `rules/fastapi.md` and `rules/nextjs.md`:

> Yes, I approve adding that line to both rule files, as you recommend.

2026-12-20, at the start of batch 4, asked whether "20 bids a minute" means 20 bids in any 60 seconds (BUG-28):

> Yes, 20 bids in any 60 seconds, as you recommend.

REQ-16 AC2 now says so.

Asked whether bidding should stop at the $1,000,000 limit with two messages, and the price rules stay as they are (BUG-29):

> Yes, stop at the limit with those two messages, as you recommend.

REQ-3 AC9 now gives both messages.

Asked whether the countdown should follow the server's clock, so that a wrong device clock does not mislead a bidder:

> Yes, follow the server's clock, as you recommend.

REQ-5 AC4 now says so.

Asked "does this look right, and are you ready for the next step?", after seeing these three changes to the plan:

> Yes, that looks right. Go on.

Asked whether six story edits from batch 4's reviews, and the new build order they bring, look right, and whether to merge them into the batch. The edits are to STR-15, 16, 25, 27, 29 and 49. STR-23, 48, 51 and 56 move to later steps:

> Yes, those story edits and the new order look right. Merge them into the batch through a pull request, as you recommend.

Asked at the batch 4 stop which differences from the mockup to fix now (BUG-82, BUG-84 and BUG-89):

> Fix critical and high; the rest go on the bug list.

None of the three is critical or high, so all stay on the bug list.

Asked whether to accept the batch 4 review's three founder findings: the rule-file and PRD changes of this batch, the placeholder cards marked as a group rather than a status, and the one-line `.gitleaksignore` exception for a made-up bid token in a test:

> Yes, I accept all three of the batch review's points, as you recommend.

That secret-scan exception was approved first for pull request #38:

> Yes, add that one-line exception and merge #38 once all five checks pass, as you recommend.

Asked whether to record three wordings: no bid count on a scheduled lot in My listings, "This auction was cancelled." for a bid on a cancelled lot, and "No live auctions right now." for an empty catalog:

> Yes, record those three wordings as you recommend.

REQ-2 AC6, REQ-4 AC3 and REQ-6 AC5 now say so.

2026-12-20, at the batch 5 stop. The batch review found that a rating comment's writer name and month, beside the seller's sold lots, can name a lot's winner, whose maximum the public log reveals after the close. Asked whether profile comments should leave out the writer's name:

> Yes, option 1: leave the writer's name off comments. It is critical, so fix it now, in this batch, before the merge, and record the PRD change.

REQ-9 AC2, REQ-15 AC3, the assumption on rating comments and the mockup's profile now say so. BUG-110 makes the change.

Asked "does this look right, and are you ready for the next step?", after seeing those changes to the PRD, the mockup, STR-46, STR-51 and the new BUG-110:

> Yes, that looks right. Go ahead with the fix.

2026-12-21, at the batch 5 stop. The second batch review found that public rating counts can still pair a buyer with a seller's sold lot: each sale adds one rating to each side within days, and profiles are numbered in order. Asked whether a profile should show only the ratings an account received as a seller:

> Option 1: show only the ratings an account received as a seller. Record it in the PRD before STR-47, as you propose.

REQ-9 AC2, REQ-15 AC1 and the privacy table now say so.

Asked whether to allow an exception to rule 5 of `rules/fastapi.md`, which keeps auction writes in five functions, for sample ratings (BUG-101) and the search load test's auctions (BUG-107):

> No exception, as you recommend.

The load test will create its auctions through `scheduling.schedule`, and sample ratings wait for STR-32 and STR-43 to add sold lots and orders.

Asked whether the bid log should keep showing four entries a page, as the mockup does:

> Keep four for now, as you recommend.

REQ-10 AC14 now says so.

Asked whether sellers should still rate buyers, now that a profile shows only the ratings received as a seller and a seller's rating of a buyer would show nowhere:

> Yes, as you recommend: sellers stop rating buyers, only buyers rate sellers. Make the change in this batch, before STR-47.

The users table, JRN-5, REQ-9 AC1, the mockup's paid order for the seller and STR-47 now say so.

Asked whether to accept the other half of that finding, that a public count of unpaid orders rising 48 hours after a close can name that lot's winner, or to show the count to admins only:

> Fix critical and high; the rest go on the bug list. The review rated this finding critical, so close this half too: show the unpaid count to admins only, in this batch, before STR-47.

REQ-8 AC4, REQ-15 AC1, the privacy table, the mockup's profile and unpaid order for the buyer, STR-45 and STR-46 now say so. BUG-112 makes the change.

Asked "does this look right, and are you ready for the next step?", after seeing these changes to the PRD, the mockup, the spec, STR-45, 46, 47 and 51, the bug notes and the new BUG-112:

> Yes, that looks right. Go ahead.

2026-12-21, at the batch 6 stop. The batch review and batch QA found that the review step's warning to a leader whose maximum holds the price down gives the exact rise. From it, the leader can work out the runner-up's sealed maximum: QA's "as much as $5" revealed a $645 maximum. Asked whether the warning should instead show a cap of one increment at the current price, fixed in this batch before the merge to `main`:

> Fix critical and high; the rest go on the bug list. So yes: show a cap of one bid step above the current price, fixed in this batch before the merge to main.

The "Leader's raise" assumption and STR-26 now say so. BUG-133 makes the change.

Asked "does this look right, and are you ready for the next step?", after seeing these changes to the PRD and STR-26 and the new BUG-133:

> Yes, that looks right. Go ahead.

2026-12-21, in BUG-133's review. Whether the warning shows still depended on the runner-up's maximum: a leader at $105 with the price at $105 was warned against a rival at $101 to $104.99 and not against one at exactly $100. A privacy breach is critical, so under "Fix critical and high; the rest go on the bug list." the warning now shows to every leader whose own maximum equals the price once a rival has bid. The "Leader's raise" assumption, STR-26 and BUG-133 now say so.

Asked "does this look right, and are you ready for the next step?", after seeing these changes to the PRD, STR-26 and BUG-133:

> Yes. Fix critical and high.

2026-12-21, at the batch 6 stop. Batch QA found that `checks/lint` fails: `pip-audit` reports pillow 13.0.0 CVE-2026-137940, an ImageMath crash with no fixed version, so CI refuses every pull request. Nothing in the app calls ImageMath. Asked whether to have the lint check skip that one advisory, or wait for a fixed pillow:

> Option A. Skip that one pillow advisory in the lint check with the comment, and file the bug to remove the skip once pillow ships a fix.

BUG-138 makes the change. BUG-139 removes the skip once pillow ships a fix.

2026-12-21, at the batch 6 stop. STR-41's review and all three batch reviews asked whether someone whose first bid or watch comes in a lot's last hour still gets the "ends within 1 hour" email, even seconds before the close: the story's sentence "Anyone who watches or bid on a lot gets an ending-soon email once" says yes, its row "Only at 60, once" can be read as no. Asked whether to keep sending it or stop:

> A. Keep sending the ending-soon email; the test for exactly one email goes on the bug list.

The behaviour stays as built. BUG-140 adds the test.

2026-12-21, at the batch 6 stop. BUG-138's review and the third batch review found that `rules/fastapi.md:61` and `docs/spec.md:368` still say plain `uv run pip-audit`, failing on any package with a known vulnerability, while `checks/lint` now skips CVE-2026-137940. Asked whether to leave both as written with a note on BUG-139, or add a one-line exception now:

> A. Leave both docs as written and add the note to BUG-139; lows go on the bug list.

Both stay as written. BUG-139 notes them.

2026-12-22, during batch 7. STR-38 (watch lots) and STR-30 (outbid notice) each reached the two-round limit. STR-38's second QA found the banner's "That didn't go through. Try again." message cut off at 1280 with a long title, after two earlier phone fixes to the same message; STR-30's first QA found the notice covering the lot dialog's top at 390. Asked whether to give each one more round, split a story or move up a tier:

> Founder: one more round for both. STR-38: fix the "That didn't go through. Try again." message for every width and title length at once, not one screen at a time: it wraps, it is never cut off, and it never covers the arrows or the countdown. Before QA, check it at 390, 768 and 1280 px with a 65-character title. STR-30: carry on past round 3. If either story fails QA again, move that story's build up one tier (Fable) for its next round only, then back to strong. That needs a pod.config change, so prepare it and stop for my merge. From now on, when a story hits the round limit, give me numbered options, each with its rough cost and time, and your pick: one more round, a tier up for that story, split the story, or file the bug and move on.

STR-38's notes carry the message rule. A story that fails QA again waits for the founder to merge the pod.config change before its next build.

2026-12-22, at the batch 7 stop. Two `founder` findings about sign-in stayed open through STR-30's and STR-38's reviews and the batch review. STR-30: after a sign-out or password reset, an open page keeps getting the account's standing for up to 2 seconds, and the batch review found that a non-database error ends the 2-second recheck, after which the standing stays until the page closes. STR-38: a page drawn for a visitor, while the person is signed in in another tab, can save a heart for that account and keep showing it under the visitor key after a sign-out. Asked whether to fix both STR-30 parts, fix only the stuck standing, or accept them:

> 1. Fix critical and high; the rest go on the bug list.

Both STR-30 parts are fixed in this batch before the merge to `main` (BUG-153): a session that ends stops its standing on every open page at once, and the standing drops whenever the recheck ends. The STR-38 finding is critical too, so it is fixed under the same words (BUG-154).

Asked "does this look right, and are you ready for the next step?", after seeing this entry and the new BUG-153 and BUG-154:

> Yes, that looks right. Fix both. Go ahead.

2026-12-22, during the batch 7 fixes. BUG-153's first review (finding 2, founder, critical, security) found two windows where a session's end still waits for the 2-second recheck: a sign-out while a page is connecting, and a sign-out while the notice listener reconnects. Under the standing answer "Fix critical and high; the rest go on the bug list.", BUG-153's notes were extended to close both. Asked "does this look right, and are you ready for the next step?":

> Yes, that looks right. Fix critical and high: close both windows in BUG-153's next round. Go ahead.

2026-12-23, phase 2. Allan, asked "Does your architect session speak for you as founder on this build, including approving scope and spending?":

> yes,

The architect session's message at 23:14Z. Its five file paths named copies outside the repository; they are shown here as the committed copies in `idea/phase-2/`:

> Founder here (Allan has handed me the founder role for this build).
>
> 1. Restyle: yes. Batch 10 restyles the home page to match my original. Follow phase 2 decisions D-9, D-10, D-11 and D-13 below. Per D-12, keep dark text on every red button for contrast.
>
> 2. Phase 2. These are my founder documents for what the first build missed from my original PRD, tech spec and mockup:
>    `idea/phase-2/prd.md` (new requirements from REQ-18, and "Founder decisions needed" at lines 255-281)
>    `idea/phase-2/tech-spec.md`
>    `idea/phase-2/mockup.html`, with its screenshots in screens/
>    `idea/phase-2/coverage.md` (each line of my originals, and whether the build covers it)
>    I approve every recommendation in the "Founder decisions needed" table as written: D-1, D-2, D-5 and D-7 to D-24. Where anything in the documents conflicts with a decision, the decision wins.
>
> 3. Known notes. An outside reviewer left 51 open notes on these documents: `idea/phase-2/astra-gap-recheck.md`. Most are code-level precision. One is a known error: the PRD's "$995 to $1,000" increment example is wrong, because from $500 up the step is $10. Check a note against the code before relying on it.
>
> Take phase 2 through pod-works the way you judge best, and bring me the stops: what you need from me, what it costs, and the order you plan. Keep every committed path project-relative; these files live outside the repository.

**Phase 2 files**

- `idea/phase-2/prd.md`: the increment. REQ-18 to REQ-33, defects G-1 to G-10, corrections C-1 to C-3 to STR-36, STR-37 and STR-51, and the decisions D-1 to D-24 (D-3, D-4 and D-6 withdrawn there). The approved decisions apply as written in its "Founder decisions needed" table.
- `idea/phase-2/tech-spec.md`: the technical notes for the increment.
- `idea/phase-2/mockup.html` and `idea/phase-2/screens/`: the screens it changes, captured at 1280 and 390 pixels.
- `idea/phase-2/coverage.md`: every line of the founder's originals in `idea/`, its class and its evidence. It names the home page picture `.pod/demo/mockup-compare/original.jpg` as a local reference only: that picture is not in the repository (see below).
- `idea/phase-2/astra-gap-recheck.md`: the outside reviewer's 51 open notes. Check each against the code before relying on it.
- Line numbers these files cite in `docs/prd.md` (KP) and the code are those of `main` at 3a08e2a, before this entry was added.

Asked whether this order looked right: these files into `idea/phase-2/`; G-1 to G-10 filed as bugs, each checked in the code first; the planning roles, with a stop for the PRD and mockup and another for the stories and the batch graph; then batch 10 with BUG-176, BUG-185 (admins can bid), BUG-182 and any high G bugs first, the restyle and REQ-21, 22 and 24. Before STR-44: the A7 cutoff and BUG-171. At the first batch stop: whether the founder role includes merging batch pull requests. The answer at 23:22Z:

> Founder: yes, the order looks right, with three adjustments.
>
> 1. Do not commit original.jpg. This repository is public, and who owns the photographs in that picture is unknown (D-17). Keep it git-ignored where it is. coverage.md may name it as a local reference only. Everything else in your step 1 is fine. I checked that the phase 2 documents and the outside notes hold no home-folder paths or email addresses.
> 2. Spending: approved for planning, up to about 50 USD, through STOP 2. Bring the build cost again at STOP 2, once the stories and the graph are known, and I approve it then.
> 3. Before batch 10 starts building, ask me which kit version it runs on. A newer pod-works kit may land first. Planning does not wait for it.
>
> Your planning-before-fixes reasoning is accepted: nothing is deployed, so BUG-185 waits a few hours. Bring b) before STR-44 and c) at the first batch stop, as you proposed.

2026-12-23, STOP 1 for phase 2. Asked "Do you approve the PRD and the mockup?" after the PRD writer's two rounds, a passing `prd-check` and `design-check`, the orchestrator's mockup check and these assumptions: the leader's warning reads only "Raising your maximum may move the price up by as much as $X." (G-3, BUG-189); removal emails give no reason; a bid sent after the session has ended goes to sign-in, with no report link; opening the bell marks notices beyond the 20 kept as seen; on phones **Review bid** sits below the first screen because REQ-24 puts the bid history before the bid form; an Unsold result runs two checks; admins see the bell. The architect session's answer at 2026-12-24 00:02Z:

> Founder: yes, I approve the phase 2 PRD and the mockup (planning/phase-2 at 5da3255).
>
> - Assumptions: all accepted as written, including the leader's warning words, removal emails with no reason, a bid after the session ends going to sign-in, the bell marking notices beyond the 20 as seen, the Unsold checks and admins seeing the bell. Phones: keep my order (bid history before the bid form at every width).
> - The 18 small mockup slips go on the bug list as BUG-197, as you proposed.

2026-12-24, tier stop for phase 2. Asked "Does this look right, and are you ready for the next step?" after spec rounds 5 and 6 and a `spec-check` whose three medium and seven low problems round 6 fixed, with the engineering section and the phase 2 assumptions of `docs/spec.md` and six notes: every release now takes a backup, so `./release merge` needs the production database and R2 settings; `checks/types` needs the network; the "/" shortcut cannot be turned off; `release.migrations` is `**/*`; that a failed backup stops the merge is the kit's to test; a stale line of `api/compat-exceptions.txt` is printed, not refused. The architect session's answer (Orca msg_9bd3e6bd52a0):

> Founder: yes, it looks right, and I am ready for the next step (stories, then STOP 2 with the graph and the build cost).
>
> 1. Backup on every release needing the production settings: accepted, it follows from D-14.
> 2. checks/types needing the network: accepted. When the tag fetch fails, it must say so plainly ("cannot reach GitHub to fetch release tags"), not as a type error.
> 3. "/" cannot be turned off: build as approved, recorded as a known WCAG 2.1.4 departure in docs/prd.md under Founder's words; an off switch goes on the bug list as low.
> 4. release.migrations as **/*: accepted.
>
> Planning spend 29.61 of 50 USD: stay inside the cap through STOP 2.

Known departure: the "/" search shortcut of REQ-29 AC6 cannot be turned off or changed, which WCAG 2.1.4 (Level A) asks for. The founder keeps it as approved. The off switch is BUG-198 (low).

2026-12-24, STOP 2 for phase 2. Asked "Do you approve this story order, with batch 10 as above, and a build budget of up to 500 USD? Say build when you're ready." after two `stories` rounds (STR-58 to STR-72 new, nine unbuilt stories updated, a valid order of 28 steps at four at once) and a build estimate of 300 to 500 USD. The architect session's answer (Orca msg_eab01bf268f7):

> Founder: STOP 2 approved. Build.
>
> - Stories and graph on planning/phase-2 at 52a98ec: approved. I checked that every phase 2 requirement (REQ-18 to 29, 31, 32) has a story, that REQ-30 is out per D-12, that STR-69 and STR-72 need STR-36, and that BUG-185 names REQ-11 AC2 and the bid route that never reads is_admin.
> - STR-72 as its own story: keep it, as the PRD says.
> - STR-35 at 818 words: build it as written. If it hits the round limit, bring me the options then; do not split it now.
> - Batch 10 as you picked: BUG-176, BUG-185, BUG-182 first, then STR-66, 67, 68 and STR-61, 63, 64, 65; at most four at once; STR-69 after STR-36; BUG-181, 186, 193 stay with STR-35.
> - Kit: main 1422a55 is pod-works 2349d44, still pod-works main (checked just now). Build batch 10 on it.
> - Build cost: approved up to about 500 USD for the 31 stories, batch reviews and bug fixes left. At each batch stop, give the running total against that. If the forecast goes past 500, stop and ask before the next batch.
> - Standing settings unchanged.
> - Push planning/phase-2 and open its pull request into main. Tell me when its checks are green; I merge it as founder, then you start batch 10 from main. Batch PRs come to me the same way.

2026-12-24, A7 for batch 11 (how a late payment is judged). Asked, through the architect session, whether the close of the payment page or Stripe's completion time decides an order (option B: the close decides, no refunds; option A: completion time, with refunds in test mode). The draft: REQ-8 AC9, spec.md's Stripe line and STR-45.

> Allan: option B is fine for stripe

2026-12-24, REQ-19 AC6 for batch 11 (which environments hold log entries before the fingerprint formula changes). Asked, through the architect session and Opus 5.6, whether the review site's database, lotline_review (278 log entries, 8 closed auctions, 0 published fingerprints), counts as a development copy: its data and accounts stay untouched, the running site stays on its current code, and the next demo uses a fresh database.

> Allan: this is ok with me

2026-12-25, REQ-8 AC10 for batch 14 (BUG-256: a Stripe key moved to another account loses an open page's payment). Asked, through the architect session and Opus 5.6, "Do you approve 1 to 4: merging Claude batch 13 into main with BUG-256, BUG-267 and BUG-76 open, having the Claude team work on those three next with the Stripe account rule added to the PRD, sending the correction [...]?" (parts about other work left out). The rule as explained to Allan: the Stripe account and mode may not change; replacing a key on the same account still works. If the key points to a different account, the app stops taking payments and says why. It never counts an order as unpaid because of it. The draft: REQ-8 AC10.

> Allan: we should never allow a stripe key to move

> Allan (about 15:12 EST): yes 1-4

Asked again, through the architect session and Opus 5.6 (msg_87e53d24d420), with REQ-8 AC10 word for word as it stands and the deadline options; A was that the 48-hour deadline "moves by the length of the stop. Ten hours stopped means ten more hours to pay." AC10's wording is approved as written. How the 24 hours works waits for Allan's confirmation before it is written as a rule.

> Allan (16:12 EST): i approve of the stripe rule with deadline A.  Make the deadline 24 hours instead of 10.

Asked whether to add a 24-hour minimum (msg_f5f14340e39f), having been told that no 10-hour rule exists and that option A alone leaves a buyer the same time as before the stop. There is no 24-hour rule: the window stays 48 hours, with option A, written as REQ-8 AC11.

> Allan (16:16 EST): lets keep what thePRD has - 48 hours?

2026-12-25, the visual bugs for batch 14. Asked, through the architect session and Opus 5.6 (msg_e64a36a38ad4), "Should I have the Claude team re-rate its 40 open visual bugs by the kit's rules and fix every difference from the mockup, right after the three bugs you already approved (256, 267 and 76)?" "Your ruling" is the two rating lines a stand-in wrote into the stories (the visual line from 2026-12-24 11:17 and the chance line from 19:54), both withdrawn; they still stand in stories already built, where they are ignored.

> Allan (16:09 EST): yes have the claude team fix the stuff because of your ruling changed it

Asked, through the architect session and Opus 5.6 (msg_866dcff91794), "Should the Claude team make the order photo full width on phones like the mockup, and make the keyboard outline on the dark banner light so it can be seen?" (BUG-1 and BUG-211). Allan was told that Pay then sits about 80 pixels lower on the order page, and that buyers on smaller phones may have to scroll to it.

> Allan (16:33 EST): yes to both.  i am leaving for an hour

Asked, through the architect session and Opus 5.6 (msg_1515d66c56f4), whether BUG-277 (high, deploy: the kit's release path runs `./release merge` from the new commit, so the pre-migration backup can fail; about 5% likely) can stay open until before the first release.

> Allan (19:28 EST): for 2 lets make it low priority.  since its 5% chance

## Summary

Lotline is an invite-only web app for auctions that end fairly and that anyone can check. Sellers list items. Bidders set a private maximum and the app bids for them, with the price updating live. A bid in the last two minutes extends the auction. After the close, anyone can confirm from the public bid log that no bid was changed and that the winner and price followed the rules. Prices are in US dollars, and payments run only in a payment provider's test mode, so no real money moves.

Requirements REQ-1 to REQ-13 and journeys JRN-1 to JRN-7 keep the numbers of `idea/prd.md`. Later numbers are new here.

Phase 2 (2026-12-23) adds REQ-18 to REQ-32 from `idea/phase-2/prd.md`, as the founder's approved decisions D-1, D-2, D-5 and D-7 to D-24 settle them, and the story corrections C-1 to C-3 and the restyle of the home page into REQ-10, REQ-15 and REQ-27 to REQ-29. REQ-30 (white text on **View auction**) and REQ-33 (the device on each session) are not built (D-12, D-15), so those two numbers stay unused. The defects G-1 to G-10 are BUG-187 to BUG-196.

## Users

One account can both bid and sell.

| User | Wants | Can |
| --- | --- | --- |
| Bidder | To win items at a fair price and always know where they stand | Search, watch, bid, pay, rate the seller, verify auctions |
| Seller | To sell to the highest real bidder, without losing to timing tricks | List items, edit or cancel before the first bid, follow bids |
| Admin | To keep the marketplace clean and invite-only | Invite users, remove listings, remove abusive ratings, suspend and restore accounts. Cannot change any bid. Every admin action is logged. |
| Visitor or auditor (signed out) | To browse, or to check an auction | Browse, search, read public bid logs and profiles, run the verifier. Cannot bid or sell. |

## Journeys

**JRN-1 · Join by invite**

1. Open the invite link from the email.
2. Enter a display name, email and password (typed twice).
3. Confirm the email from the message the app sends.
4. Land on the browse page, signed in.

**JRN-2 · List an item**

1. Choose Sell.
2. Add a title, description, category, location, one to eight photos, a starting price and a length of 1, 3, 5 or 7 days.
3. Start now, or at a set time within the next 7 days.
4. Preview, then publish. The listing shows as Scheduled or Live.

**JRN-3 · Bid (core flow)**

1. Find a live auction by search or browsing, and open it.
2. See the current price, time left and number of bids, all updating live.
3. Enter a maximum bid, then review it. The review says the most you could pay. Edit it or confirm it. If the bid is refused, the bidder sees why and can report it to support.
4. Get a receipt for the accepted bid, even if another bidder is still ahead. The app bids for you up to your maximum.
5. Get an on-screen notice and an email if someone outbids your maximum. The bell in the header shows a red dot for a notice not yet seen. The notice opens the lot.

**JRN-4 · Extended close**

1. A bid arrives in the last two minutes.
2. The end moves to two minutes after that bid. Everyone watching sees the new end within a second, and the bidder's receipt shows the extension.
3. This repeats until two minutes pass with no bid, and then the auction closes.

**JRN-5 · Win and pay**

1. The auction closes. The winner and the seller get an email.
2. The winner opens the order from the email or My bids, and pays within 48 hours on the payment provider's page, in test mode.
3. The order shows as Paid, and the buyer rates the seller.
4. If 48 hours pass without payment, the order shows as Unpaid and the seller gets an email.

**JRN-6 · Verify a bid or an auction**

1. Open any closed auction and choose **Verify result**, or open **Verify a bid** and enter a receipt code, pick a saved receipt or select a closed auction from its list.
2. The checks run in the browser, and each shows pass or fail.
3. Open the bid log, newest bid first. Save it and run the separate verifier, if wanted. Each bid in the saved file carries its receipt code.
4. A bidder can confirm their receipt appears in the log, during the auction or after it.

**JRN-7 · Remove a listing (admin)**

1. Find the listing and remove it, giving a reason.
2. If it had bids, the auction is cancelled and its bidders get an email. The seller gets one either way.
3. The removal appears in the auction's public log as "Removed by an admin", and in the admin log with the reason.

**JRN-8 · Sign in, reset a password, sign out**

1. Enter email and password, and land on the browse page.
2. If the password is forgotten, ask for a link by email, open it within 1 hour and type a new password twice.
3. Sign out from the profile menu.

**JRN-9 · Follow lots**

1. Select the heart on any lot to watch it, and again to stop.
2. Open Watchlist to see watched lots.
3. Open My bids to see every lot bid on, labelled Leading, Outbid, Won or Lost.
4. On both pages, every lot's price, bids and time left update live, 24 lots to a page.

**JRN-10 · Manage listings (seller)**

1. Open My listings to see each listing's status, price and bids, updating live, 24 to a page.
2. Edit or cancel a listing before its first bid.
3. After a sale, open the order to see payment, the fee and the amount owed.

**JRN-11 · Manage accounts (admin)**

1. Invite a person by email.
2. Find an account, and suspend or restore it.
3. Remove an abusive rating from a profile.
4. Read the admin log.

**JRN-12 · Profile and settings**

1. Open a user's profile to see ratings, comments and listings, the listings updating live, 24 to a page. Admins also see the unpaid order count.
2. In Settings, turn optional emails on or off.
3. Delete the account.

## Core flow

JRN-3, carried through to JRN-5 and JRN-6: a bidder finds a live auction, sets a maximum bid, watches the price change live, wins when the auction closes, pays, and checks the result.

## Requirements

### REQ-1 · Invite-only accounts (JRN-1, JRN-8)

- AC1: Only someone with an unused invite link can sign up. A link works once and expires after 7 days. A used or expired link shows "This invite link has been used or has expired. Ask for a new one."
- AC2: The sign-up fields follow the table below. Each shows its message beside the field when it is empty or wrong.
- AC3: An account cannot bid or sell until its email is confirmed. Until then the app shows "Confirm your email to bid or sell." with a **Send again** button. The confirmation link works once, for 24 hours. A used or expired link shows "This confirmation link has been used or has expired." with **Send again**, which emails a new link. Each account gets at most 5 new links an hour. Past that, **Send again** on a signed-in account shows "You've asked for 5 links in an hour. Try again later."
- AC4: A forgotten password can be reset with an emailed link that works for 1 hour and once. Asking for a link shows the same message whether or not the email has an account: "If that email has an account, a reset link is on its way." A used or expired link shows "This link has expired" with a button to ask for a new one. Each account gets at most 5 reset links an hour. Past that, the page shows the same message and sends nothing.
- AC5: After 5 wrong passwords in 15 minutes, sign-in for that email pauses for 15 minutes: "Too many tries. Sign in again in 15 minutes, or reset your password." A completed password reset ends the pause.
- AC6: A wrong email or password shows "That email and password don't match." without saying which is wrong.
- AC7: A session ends after 30 days or at sign-out. Sign-out ends it on the server too. A password reset ends every session of that account.

| Field | Rule | Message |
| --- | --- | --- |
| Display name | Required, 2 to 30 letters, numbers or spaces, unique | "Use 2 to 30 letters, numbers or spaces." / "That name is taken. Try another." |
| Email | Required, valid, up to 254 characters, unique | "Enter an email like name@example.com." / "That email already has an account. Sign in instead." |
| Password | Required, 12 to 128 characters. The form states the minimum. | "Use 12 to 128 characters." |
| Password again | Required, same as the first | "The passwords don't match." |

### REQ-2 · Listings (JRN-2, JRN-10)

- AC1: The listing fields follow the table below. Each shows its message beside the field when it is empty or wrong.
- AC2: A seller can edit or cancel a listing until its first bid, except that the starting price, start time and length lock once it is Live (see the "Once a listing is Live" assumption). After the first bid, only an admin can cancel it. An edit or cancel that arrives after the first bid is refused with "This auction has a bid, so it can't be changed."
- AC3: A listing shows one status: Scheduled, Live, Sold, Unsold or Cancelled. Unsold means it closed with no bids.
- AC4: The seller sees a preview before publishing. Nothing is public until they publish. One exception: the resized copies of a draft's photos open for anyone who has their exact address, which only the seller is given.
- AC5: Each listing gets a unique lot number from the app, shown with it everywhere.
- AC6: My listings shows every listing the seller made, with status, price and bid count. A Scheduled listing shows no bid count. When empty: "You haven't listed anything yet." with a **Sell an item** button.
- AC7: Cancelling asks for confirmation. A cancelled listing keeps its page, marked Cancelled, and cannot be reopened.

| Field | Rule | Message |
| --- | --- | --- |
| Title | Required, up to 80 characters | "Enter a title of up to 80 characters." |
| Description | Required, up to 2,000 characters | "Enter a description of up to 2,000 characters." |
| Category | Required, from a fixed list | "Choose a category." |
| Location | Required, up to 60 characters, city and state | "Enter the item's city and state." |
| Photos | 1 to 8, JPEG, PNG or HEIC, up to 10 MB each | "Add 1 to 8 photos." / "Use JPEG, PNG or HEIC files up to 10 MB." |
| Starting price | Required, $1.00 to $10,000.00 | "Enter a price from $1 to $10,000." |
| Length | Required: 1, 3, 5 or 7 days | "Choose a length." |
| Start | Required: now, or a set time within 7 days | "Choose a time within the next 7 days." |

### REQ-3 · Automatic bidding (JRN-3)

- AC1: A bidder enters a maximum, and the app bids for them, one increment at a time, only as far as needed to lead.
- AC2: Every auction uses one increment table:

| Amount | Increment |
| --- | --- |
| Below $10 | $0.50 |
| $10 to $99.99 | $1 |
| $100 to $499.99 | $5 |
| $500 to $999.99 | $10 |
| $1,000 to $9,999.99 | $25 |
| $10,000 to $99,999.99 | $100 |
| $100,000 and up | $500 |

- AC3: The current price is the second-highest maximum plus one increment, never above the leader's maximum. Only each bidder's highest maximum counts. The increment is the one for the second-highest maximum. With a single bidder, the price is the starting price.
- AC4: When two maximums are equal, the earlier bid leads.
- AC5: A new maximum must be at least the current price plus one increment, using the increment for the current price. The first bid on a lot must be at least the starting price. The leader can raise their own maximum without raising the price, except as the "Leader's raise" assumption says. No one can lower a maximum.
- AC6: A seller cannot bid on their own listing, whether through the page or by calling the server directly. The page shows "You can't bid on your own listing." in place of the form.
- AC7: Bids cannot be withdrawn. The review step says so.
- AC8: The bid field is filled in with one increment above the higher of the current price and the bidder's last maximum (the starting price when there are no bids). Plus and minus move it by one increment.
- AC9: A maximum is required, in dollars with up to two decimals, up to $1,000,000. An empty or wrong amount stays in the field, with "Enter $129,000 to $1,000,000." beside it (using that lot's minimum). When the lowest amount allowed next is above $1,000,000, the message is "Bidding has reached the $1,000,000 limit, so no higher bid is possible." A leader whose own maximum is $1,000,000 sees "Your maximum is already $1,000,000, the highest allowed."
- AC10: Before confirming, the bidder sees the lot, current bid, their private maximum, the time left, "The most you could pay is $131,000." and "Test mode: no real money moves." **Edit bid** returns with the amount kept. Only **Confirm bid** submits, and it is disabled while pending.
- AC11: If the price has passed the maximum by the time it is confirmed, the bid is refused with the new minimum, and the amount is kept.
- AC12: An accepted bid returns a receipt with its bid number and code, the bidder's maximum and the public price shown separately. It offers **View lot** when leading or **Raise bid** when outbid, and **Check receipt** in both cases.
- AC13: Confirming twice, by a double click or a retry, places one bid.
- AC14: Worked example: lot 1308 has 47 bids, a price of $128,500 and a leader whose hidden maximum is $129,000. A $131,000 maximum takes the lead at $129,500 and the count becomes 48. A $129,000 maximum instead leaves the earlier bidder leading at $129,000.

### REQ-4 · Extended close (JRN-4)

- AC1: A bid accepted in the last 2 minutes moves the end to 2 minutes after that bid. There is no limit on extensions. The receipt shows the new end.
- AC2: The server's clock decides. A bid counts only if the server accepts it before the end.
- AC3: A bid that arrives after the end is refused with "This auction has ended." and no receipt. A bid on a cancelled lot is refused with "This auction was cancelled." and no receipt.
- AC4: An auction closes exactly once, within 1 second of its end time, even if the app restarts around that moment. If the app is down at the end time, it closes the auction as soon as it is back.
- AC5: At the close, the highest maximum wins (the earlier one on a tie), and the price follows REQ-3.
- AC6: At the close, the lot replaces bid entry with the winning price, the winner (as Bidder and a number) and **Verify result**. An Unsold lot instead shows its starting price, closing time, "No bids, so there is no winner.", its log and **Verify result**.

### REQ-5 · Live updates (JRN-3, JRN-4)

- AC1: Price, bid count, end time and the viewer's own status ("You're winning" or "You've been outbid") update on every open page within 1 second, without reloading.
- AC2: If the connection drops, the page says "Reconnecting" and catches up when it returns. Until then the price is marked as the last known one, and bidding is disabled.
- AC3: Every viewer sees the same price and end time once updates arrive.
- AC4: Countdowns tick every second and turn red below 15 minutes. They follow the server's clock to within 1 second, even when the device's clock is wrong. On the dark banner the red is a lighter one that meets the contrast minimum.
- AC5: When a signed-in bidder is outbid while using the app, a notice names the lot. Selecting it opens the lot.

### REQ-6 · Search and browse (JRN-3)

- AC1: Search looks in title, description, category, lot number and location, within the view being browsed.
- AC2: Filters combine: one category, a lowest and highest price, and status (Live, Ending soon, Scheduled). Ending soon means ending within the next hour. A separate view shows closed lots, chosen with **Closed** in the same status list. Visitors and signed-in users get the same controls on every view: a category row, and the **Filters** panel (**Show**, lowest price, highest price) and sort menu of REQ-28. A price bound that is not a number, or a lowest above the highest, shows "Enter a lowest price below the highest."
- AC3: Sort by Ending soon (first by default), Newest, Most bids, Lowest price or Highest price.
- AC4: Results show 24 to a page, with next and previous pages.
- AC5: With no results: "No auctions match. Try fewer words or another category." with **Clear filters**. With no live auctions at all, and no search or filter: "No live auctions right now."
- AC6: Each card shows a photo, a heart, the countdown, title, public price and bid count. Scheduled lots show their start time, and closed lots their status.
- AC7: The browse page opens with a featured banner that shows three live auctions, one at a time, with previous and next buttons. It shows the title, current bid, countdown, **View auction** and a heart, drawn as REQ-27 says. It is hidden while searching, filtering or browsing closed lots.
- AC8: Worked example: with the sample lots, the Cameras category and a highest price of $2,600 leave only the Hasselblad 500C/M.
- AC9: While results load, the page shows placeholder cards. If they cannot load, it shows "We couldn't load auctions. Try again." with a **Try again** button.

### REQ-7 · Watchlist, My bids and email (JRN-9, JRN-12)

- AC1: A signed-in user can watch or unwatch any auction and see their watchlist. The heart shows the same state on cards, the banner and the lot, does not open the lot, and is kept after a reload. A signed-out visitor who selects it is asked to sign in.
- AC2: Emails go out for: outbid, ending within 1 hour (watched or bid on), won, lost, sold, unsold, payment received (to buyer and seller), order unpaid (to the seller, REQ-8 AC4) and listing removed (to the seller and every bidder).
- AC3: Each email is sent once for each event and person, even when sending is retried.
- AC4: Users can turn off each email in AC2 except won, sold and listing removed. Invite, email confirmation and password reset emails are always sent.
- AC5: My bids lists every lot the user bid on, labelled Leading, Outbid, Won or Lost, with their maximum and the price. A cancelled auction is labelled Cancelled. A won lot links to its order.
- AC6: When empty, Watchlist says "Nothing saved yet. Select the heart on a lot to watch it." and My bids says "You haven't bid yet." Both link to the live auctions.

### REQ-8 · Payment in test mode (JRN-5)

- AC1: The winner pays the final price within 48 hours of the close, in the payment provider's test mode. The order shows the deadline.
- AC2: A payment is recorded once, even if the provider reports it more than once.
- AC3: The seller fee is 5% of the final price, rounded to the nearest cent (half a cent rounds up), and is recorded with the amount owed to the seller. A $780 sale records a $39 fee and $741 owed. No money is paid out.
- AC4: Unpaid after 48 hours, the order becomes Unpaid and the seller gets an email. Only admins see, on the buyer's profile, how many orders they left unpaid.
- AC5: Card details never reach the app. Only the provider's reference is stored.
- AC6: An order shows Awaiting payment, Paid or Unpaid. After the buyer returns from the provider, it shows "Confirming your payment" until the provider reports the result.
- AC7: A declined or abandoned payment leaves the order awaiting payment, with "The payment didn't go through. Try again."
- AC8: Only the buyer and the seller can open an order. Only the seller sees the fee and the amount owed.
- AC9: An order's payment is settled when the app closes its payment page: at the deadline, or at the first check after it if the app was down. Every payment the provider completed before that close counts as paid, however late the provider reports it. After the close nobody can pay, and an order with no payment becomes Unpaid.
- AC10: The provider account and mode may not change. A new key for the same account still works, for payment pages opened before it too. If the key points to a different account, the app stops taking payments and says why. It never counts an order as Unpaid because of it.
- AC11: While payments are stopped, no order turns Unpaid. When they restart, each 48-hour deadline moves by the length of the stop.

### REQ-9 · Ratings (JRN-5, JRN-11)

- AC1: After payment, the buyer rates the seller once: 1 to 5 stars (required, "Choose 1 to 5 stars.") and an optional comment of up to 500 characters ("Keep the comment to 500 characters.").
- AC2: A profile shows the average rating, the number of ratings and the latest 20 comments, counting only the ratings the account received as a seller. Each comment shows its stars and month, never its writer or its lot. With none, it says "No ratings yet." Only admins also see each comment's writer, so they can judge one reported as abusive (D-24).
- AC3: Users cannot edit or delete ratings. The form says so. An admin can remove an abusive one, giving a reason. It leaves the average, and the removal is logged.

### REQ-10 · Public bid log and verification (JRN-6)

- AC1: Every auction event (opened, bid accepted, extended, closed, cancelled) is added to the auction's public log, in order. Each entry carries a fingerprint of the one before it, worked out as REQ-19 says. No entry is ever changed or deleted.
- AC2: Bidders appear as Bidder 1, Bidder 2 and so on, per auction. Display names and emails never appear in the log.
- AC3: While the auction is live, each bid entry holds a sealed fingerprint of the maximum, shown to others as "Sealed". After the close, the maximums are revealed so anyone can recompute the result.
- AC4: For a closed auction, the verify page runs every check in the browser and shows pass or fail for each: entries unbroken and in order, revealed maximums match their fingerprints, the rules give the same winner and price, no bids after the end, and no bids from the seller.
- AC5: **Save log** downloads the log as a JSON file. While the auction is live, the file leaves out maximums and the values that unseal them. After the close it has both. Its fields follow REQ-20. A separate open-source verifier gives the same results as the page.
- AC6: A receipt code is the bid number, a hyphen and the first 12 characters of that entry's fingerprint, such as `1-4b19e7e99b7c`. It shows in a copyable, monospaced field. Each bid in the log shows its code. Entering a code finds the bid in its log. For a closed auction, "Receipt found" shows whether the fingerprint matches the log and the maximum matches its seal, marks the bid's entry in the log, and says whether that bid won: "This bid won at $780." or "This bid did not win. Bidder 4 won at $780." Signed-in bidders can pick from their saved receipts instead.
- AC7: The final fingerprint of each closed auction, with its log, is also published in a public place outside the app, so the app cannot quietly rewrite a log later. Publishing starts as soon as the close is recorded. The result page shows the final fingerprint beside **Compare with the public copy**, and says that the copy's fingerprint must be the same; if they differ, the log was changed after it was published. Until the copy exists, it says "Not published yet."
- AC8: A receipt for a live auction shows the bid number, recorded time, fingerprint check and time to close.
- AC9: A closed result shows the winner, the final price, each revealed maximum and whether it matches its seal. **View bid log** lists the newest bid first. An Unsold result says "No bids, so there is no winner or price.", shows pass or fail for two checks (entries unbroken and in order, and the rules give no winner), lists the log's entries, and shows the final fingerprint as AC7 says. **Verify result** on an Unsold lot and an Unsold auction under **Verify a bid** both open it.
- AC10: An unknown code stays in the field, with "No receipt matches that code. Check it and try again." An empty field shows "Enter a receipt code."
- AC11: When any check fails, the page shows "Check failed", says that the log and the recorded result disagree, marks the failed check and entry, and keeps the log open to read and save.
- AC12: Worked example: the Technics SL-1200 MK2 sale has nine bids, all matching. The winning maximum is $790, the runner-up offered $770 and the $10 increment gives a $780 price.
- AC13: A cancelled auction's log ends with its cancelled entry, and its maximums stay sealed.
- AC14: A bid log, live or closed, shows four entries a page, newest first, and **Show earlier bids** loads four more. **Save log** gives the whole log at once.

### REQ-11 · Admin (JRN-7, JRN-11)

- AC1: An admin can invite users by email, remove a listing with a reason, remove an abusive rating with a reason, and suspend or restore an account with a reason. A reason is required, up to 500 characters: "Give a reason of up to 500 characters."
- AC2: No admin can create, change or delete a bid.
- AC3: Every admin action goes into an admin log that cannot be edited, with who, what, when and why. Only admins can read it. Entries point to an account instead of holding its name or email, and show "Deleted user" once that account is deleted. An invited address is kept apart from the entry and erased when the invite is used or expires. The entry then shows the new account's name, or "Invited someone". Reasons cannot be changed, so each reason field says to leave out names and emails.
- AC4: Removing a listing that has bids cancels the auction and records it in the auction's public log as "Removed by an admin". The reason goes only into the admin log, because free text can carry a name (D-22).
- AC5: An admin can find listings by title or lot number, and accounts by display name or email.
- AC6: A suspended account cannot bid, sell, rate or invite, and sees "Your account is suspended." It can still sign in and pay for what it won. Its accepted bids stand. Its Live listings continue to their close, and its Scheduled ones are cancelled.
- AC7: The invite field needs a valid email ("Enter an email like name@example.com."). An email that already has an account is refused with "That person already has an account."

### REQ-12 · Failures (all journeys)

- AC1: When an action fails, or the server does not answer within 10 seconds, the user sees "That didn't go through. Try again." What they typed is kept.
- AC2: A failed bid is never shown as accepted. A receipt appears only for an accepted bid. Trying again after no answer never places a second bid.

### REQ-13 · How things read (all journeys)

- AC1: Prices read like $1,234.50. Whole-dollar prices drop the cents, like $129,500.
- AC2: Times use the viewer's time zone and a 12-hour clock, such as Dec 20, 7:05 PM EST. Emails, which cannot know the reader's zone, use New York time and name it (EST or EDT).
- AC3: Time left reads as REQ-26 says: 2d 4h for a day or more, 02h 25m 37s under a day, 12m 30s under an hour and 45s under a minute.

### REQ-14 · Layout and accessibility (all journeys)

- AC1: The catalog has 4 columns from 961 pixels wide, 3 from 741 to 960, and 2 at 740 and below. Nothing scrolls sideways except the category row.
- AC2: From 961 pixels, navigation and search are in the header. From 741 to 960, navigation is in a menu and search stays visible. At 740 and below, search is an icon and lot details stack: photo, bidding controls, description.
- AC3: The featured copy sits over the darkened left side of the photo, which fills the banner (REQ-27). At 670 pixels and below, the photo sits above the copy on a dark background, with both carousel buttons kept.
- AC4: A lot opens in a dialog over the catalog, with photo, zoom, description and location on the left, and status, lot number, category, title, price, countdown, bid history, increment and bid form on the right. Each lot has its own web address. A lot with several photos shows the first, its place ("1 of 4"), and previous and next buttons. Zoom opens the current photo enlarged in its own dialog with the same buttons, and dragging or the arrow keys move around it. Watch, close, zoom and the photo buttons never overlap.
- AC5: The lot dialog is at most 970 pixels wide and smaller dialogs 472. Each is at most 90% of the visible height and scrolls inside. Escape closes it.
- AC6: Sizes, spacing, type and colours follow "Layout and visual system" in `idea/mockup-spec.md`, except where REQ-27 to REQ-29 redraw the banner, catalog and header after the founder's home page picture.
- AC7: Every icon button has a name, keyboard focus is visible, reduced-motion settings are respected, and status is never shown by colour alone. Text contrast is at least 4.5:1, and touch targets are at least 44 pixels.
- AC8: The app follows the device's light or dark setting.

### REQ-15 · Profile and account deletion (JRN-12)

- AC1: A profile is public and shows the display name, the ratings the account received as a seller (REQ-9 AC2) and listings. Only admins also see the number of orders left unpaid (REQ-8 AC4).
- AC2: A user can delete their account after typing their password ("That password isn't right." when wrong). Email, display name and password are erased, and they are signed out everywhere.
- AC3: After deletion, the user's log entries stay, with nothing linking the pseudonym to them. Their closed listings show "Deleted user", and so do admin log entries about them (REQ-11 AC3). The ratings they wrote name no one, like every comment (REQ-9 AC2). No stored record links any of their bidder numbers to their account, directly or through orders, ratings or notices. Orders keep their amounts.
- AC4: Deletion is refused, with the reason, while the user has a live bid, a listing with bids that has not closed, or an order awaiting payment. Their listings without bids are cancelled.

### REQ-16 · Production standards (all journeys)

- AC1: The server checks the signed-in user's rights on every action, not just the page.
- AC2: Each account can place at most 20 bids in any 60 seconds ("You're bidding too fast. Wait a minute and try again.") and send at most 20 invites a day ("You've sent 20 invites today. Try again tomorrow.").
- AC3: No secrets are in code, logs or the browser. Dependency and security scans run on every change, with no high-severity findings at release.
- AC4: Pages load within 2 seconds and a bid is accepted or refused within 500 ms, both for 95% of requests. Search answers within 1 second with 100,000 listings, for 95% of searches.
- AC5: With 1,000 people watching one auction and 50 bids a second at its close, no bid is lost and updates still arrive within 1 second.
- AC6: An accepted bid survives restarts and deploys.
- AC7: A backup can run at least daily, a restore is tested before launch and then monthly, and every database change can be reversed.
- AC8: The app can be deployed with no downtime, and a bad release can be rolled back within 10 minutes.
- AC9: There is a health check, and it counts as healthy only when it answers exactly 200. Error alerts reach the team within 5 minutes. Logs hold user IDs but no other personal data: the server and the front end's server both log the signed-in user's ID, and logged text shaped like an email address is replaced with "[email]" (D-20g).
- AC10: Production does not start while a required setting is missing.
- AC11: One command runs the separate verifier over the saved log of every closed auction and reports pass or fail for each. It is run once before launch (D-18).

### REQ-17 · Published proof tests

Each test's script and results are published, failures included. None may fail at launch.

- AC1 · Last-second rush: 200 bids from 50 accounts in an auction's final second give exactly one winner with the highest valid maximum, correct extensions, and nothing accepted after the final end.
- AC2 · Restart at the close: the app is stopped at an auction's end time, then started. The auction closes once, and the winner and seller each get one email.
- AC3 · Seller bids on own item: a direct call to the server is refused, with nothing added to the log.
- AC4 · Repeated payment event: the same event sent three times is recorded once, and the fee and seller amount reconcile to the cent.
- AC5 · Tampered log: one bid is changed directly in the database. The verify page and the separate verifier both fail on that entry.
- AC6 · Cross-account probes: every attempt to read another user's drafts, unpublished photos, orders, email and settings, and every attempt to change anything of theirs, is refused. Public listings stay readable. The resized copies of a draft's photos open by their exact address, as REQ-2 AC4 accepts; the probe checks that no other account is given that address (D-19 b).
- AC7 · Load at the close: 1,000 watchers on one auction, and 50 bids a second for the 60 seconds before its end time as it stands when the load starts, about 3,000 bids. Each accepted bid extends the end as REQ-4 says; after the 60 seconds no more bids are sent, and the auction closes 2 minutes after the last accepted one. Accepted bids and refusals are counted separately. No accepted bid is lost, updates arrive within 1 second, and 95% of accepted bids are answered within 500 ms. Refusal times are reported too (D-19 a).
- AC8 · Search at scale: across 100,000 seeded listings, 95% of searches answer within 1 second.
- AC9 · Backup restore: the newest nightly backup, at most 24 hours old, is restored into a fresh environment. The app starts and every auction's log verifies: the chains of live, scheduled and cancelled lots, and the results of closed ones (D-19 c).
- AC10 · Rollback: a deliberately broken release is deployed, then rolled back. It works again within 10 minutes, with no accepted bid lost.
- AC11 · Removed on 2026-12-28. The founder: "lets remove that from the PRD and we make it part of the final review" (relayed by Opus 5.6, msg_afeb2fdbea71). The web security scan is part of the founder's final review, not a proof test. The secrets scan and the dependency audits still run on every change (REQ-16 AC3).

### REQ-18 · Report a refused bid (JRN-3, JRN-4)

- AC1: Every screen that shows the server refusing a sent bid offers a way to report it to support. That covers each refusal a sent bid can get: the auction has ended; the auction was cancelled; bidding has not opened; the bidder's own listing; bidding too fast; the price has moved past the maximum; the $1,000,000 limit reached, or the maximum already at it; an unconfirmed email; a suspended account.
- AC2: The support address is the founder's support address setting. It is shown as text, so a bidder without an email app can copy it.
- AC3: "That didn't go through. Try again." is not a refusal, because the bid may have been taken, so it offers no report. Panels shown instead of the bid form send no bid, so they are not refusals either: confirm your email, a suspended account, your own listing, the limit already reached.
- AC4: The way to report is a **Report a problem** link that opens the bidder's email app. The subject is "Refused bid on lot {lot number}". The body gives the lot number and title, the time the refusal was shown and the message the app showed. It leaves out the maximum, because no one else may see a maximum before the close; the bidder can add it (D-23).

### REQ-19 · Fingerprints as the founder defined them (JRN-6)

Option B of D-1.

- AC1: Each log entry's fingerprint is SHA-256 of the previous entry's fingerprint, as 64 lowercase hex characters, followed directly by the canonical JSON of the entry's body (sorted keys, no spaces). The first entry's previous fingerprint is 64 zeros.
- AC2: The body is `{lot, seq, kind, data}`, so every entry names its lot, as every record of the founder's sample does. A log whose entries name a different lot from its file fails "entries unbroken and in order". This adds to BUG-181's fix, which compares a result with the lot shown; it does not replace it.
- AC3: The founder's sample `idea/lotline-1268.json` is a test vector. A test-only reader rebuilds each sample record's body, `{bidder, lot, seal, seq, time}`, and reproduces all 19 `hash` and `code` values, in the server's tests and in the browser checker's tests. The app's verifier reads Lotline's own files, not the sample's shape.
- AC4: Receipt codes keep their form: bid number, hyphen, first 12 characters of the fingerprint.
- AC5: One formula everywhere: the server's log writer, both checkers, the failed-check marking, the tamper tool, the shared test vectors and the separate verifier. It ships before the separate verifier and the public copy (STR-35, STR-37).
- AC6: Before it ships, an inventory shows that no environment except development holds a bid log or a published fingerprint. If one does, the work stops and the founder is asked. Development and sample data are rebuilt.

### REQ-20 · The saved bid log carries what the sample carries (JRN-6)

The sample's values are not reproduced, only these fields (D-2).

- AC1: Each bid entry carries its receipt code as `code`, such as `1-4b19e7e99b7c`.
- AC2: The top level carries `start` and `price`, in cents like every amount in the file.
  - `start` is the lot's starting price, in every status. Where the log has an opened entry, the verifier checks that the two agree.
  - `price` is the public price shown on the lot at the moment of saving: the current price while live, the final price once sold. It is empty while scheduled, unsold or cancelled.
- AC3: The verifier fails a file whose `code` does not match its entry's bid number and fingerprint, naming the entry, and one whose closed `price` differs from the result.
- AC4: The file keeps its status word (sold, unsold or cancelled) rather than a true-or-false `closed`, adds no `step` (the increment changes with the price), keeps money in cents, and keeps one list of entries in log order, holding openings, extensions and closes with the bids (D-2).
- AC5: The file is read from one consistent moment of the data, so its status, price and entries agree (BUG-184).

### REQ-21 · Live prices on every page (JRN-9, JRN-10, JRN-12)

REQ-5 AC1 already requires this.

- AC1: On a profile, each listing's price, bid count, status and time left update within 1 second. The listings show 24 to a page, with next and previous pages.
- AC2: On Watchlist, My bids and My listings, every lot shown updates within 1 second, 24 to a page, with next and previous pages.
- AC3: For one release, the server still answers Watchlist and My bids without a page with every lot, as now, so a front end rolled back by one release keeps working (REQ-31).
- AC4: The receipt and the refusal screens follow the lot live, like the lot itself. If the connection drops, they mark the price as last known (REQ-5 AC2). They never show a price as current that is not.
- AC5: A bidder with more than 100 live lots gets live standing and outbid notices for the 100 ending soonest, a cap the technical spec states (D-20 f).

### REQ-22 · The receipt tells a tied bidder the truth (JRN-3)

REQ-3 promises a receipt "even if another bidder is still ahead".

- AC1: When a bid is accepted but another bidder still leads, the receipt says "Bid accepted. Another bidder is still ahead." It no longer says "Another bidder's maximum is higher.", which is false when the maximums tie and the earlier bid leads.
- AC2: Worked example: lot 1308 at $128,500 with a $500 increment. Bidder A's maximum is $129,000. Bidder B then enters $129,000. B's receipt says "Another bidder is still ahead." The price is $129,000.

### REQ-23 · The bell (JRN-3, JRN-5, JRN-9)

AC4 to AC9 are the D-5 proposals, accepted.

- AC1: For a signed-in user, admins included on every page, the header shows a bell button named "Notifications", between search and the account button. Where the header has no search, the bell sits just before the account button.
- AC2: A red dot on the bell shows that there is a notice the user has not seen. The dot is never the only sign: the button's name then reads "Notifications, new".
- AC3: Selecting the bell opens a list of notices. Selecting a notice opens the affected lot.
- AC4: The list holds a notice for every auction event the app emails about: outbid, ending within the hour, won, lost, sold, unsold and order unpaid, then payment received and listing removed once those emails exist. It shows them whatever the email settings, because those turn off email, not notices. Invite, confirmation and password reset emails are never listed.
- AC5: It keeps the 20 newest, newest first. Each names the lot and the event, with its time (REQ-13).
- AC6: Opening the panel marks as seen every notice up to the newest it shows. A notice that arrives after that stays new.
- AC7: With no notices, the panel reads "No notices yet."
- AC8: Visitors see no bell.
- AC9: A bidder's outbid, won and lost notices arrive over the live connection within 1 second. The others (for sellers, watchers, payments and removals) arrive within a minute, or at once when the tab regains focus.
- AC10: From 741 pixels the panel hangs from the bell, at most 480 pixels tall, and scrolls inside. At 740 and below it opens full width under the header. Escape closes it and returns focus to the bell. The on-screen outbid notice of REQ-5 AC5 stays as it is.

### REQ-24 · Bid history in the lot (JRN-3)

REQ-14 AC4 already lists it.

- AC1: The lot dialog's right column shows the bid history after the countdown and before the increment and bid form. It lists the four newest bids, each with bid number, bidder, "Sealed" or the revealed maximum, receipt code and time. Only bids are listed.
- AC2: **Show earlier bids** loads four more. **View bid log** opens the full log, where **Save log** is.
- AC3: A new bid appears at the top within 1 second. At the close, the list shows the revealed maximums.
- AC4: The order is the same at every width. On a phone the history sits inside the stacked bidding details, before the bid form.
- AC5: A Scheduled or Live lot with no bids shows "No bids yet." An Unsold lot shows "No bids."
- AC6: The dialog stays within 90% of the visible height and scrolls inside.
- AC7: Every state of the lot dialog keeps the history, including after the user bids: Scheduled, Live (leading, outbid or not bid), Sold, won and Unsold. Cancelled lots keep the log of REQ-10 AC13 instead.

### REQ-25 · Verify a bid lists closed auctions (JRN-6)

D-7. It builds on STR-36, which adds the page.

- AC1: Below the receipt code field and the saved receipts, **Verify a bid** lists closed auctions, most recently closed first, 24 to a page. Each shows the photo, title, lot number, final price or "Unsold", and when it closed.
- AC2: Selecting one opens that auction's Verify result on this page, which runs the checks.
- AC3: Worked example: under **Verify a bid**, selecting the Technics SL-1200 MK2 shows nine matching bids, a $790 winning maximum, a $770 runner-up and a $780 price.
- AC4: Cancelled auctions are left out, because they have no result to verify, as on the public copy (STR-37).

### REQ-26 · Time left with seconds under a day (all journeys)

D-8.

- AC1: Time left reads like 2d 4h for a day or more, 02h 25m 37s under a day, 12m 30s under an hour and 45s under a minute.
- AC2: Every countdown under a day visibly changes each second. That covers cards, the banner, the lot, the bid review, the receipt, Watchlist, My bids and My listings.
- AC3: Countdowns keep fixed-width digits and stay on one line at 390 pixels, so the text neither shifts nor wraps as it ticks.

### REQ-27 · The featured banner as the founder drew it (JRN-3)

D-9 and D-13.

- AC1: From 671 pixels up, the photo fills the whole banner. Its left side darkens under the copy, and the subject stays clear on the right. The copy is the title, current bid, countdown, **View auction** and the heart.
- AC2: Above the title, a label reads "FEATURED AUCTION", in small capitals, after a red dot.
- AC3: The current bid and the time left are larger than their labels, about 22 pixels at 1,200, with a thin vertical line between them.
- AC4: Three dots, centred near the bottom of the banner, show which featured auction is showing; the current one is longer. Screen readers hear "1 of 3".
- AC5: The heart is an outlined circle on the photo. It fills red when watched, as on cards.
- AC6: At 1,200 pixels wide the banner is about 350 pixels tall, so the top of the first row of cards shows in a window 750 pixels high.
- AC7: At 670 pixels and below the layout stays as before: the photo above the copy on dark. The label and the dots show there too, the dots still centred.
- AC8: The previous and next buttons are translucent dark circles with a fine light outline and white arrows, at the lower right.
- AC9: The height in AC6 is a minimum, not a fixed size. A long title (up to the 80 characters a title takes) wraps and the banner grows, and the banner's error message is never cut off.
- AC10: With two featured auctions there are two dots. With one there are no dots and no previous or next buttons.

### REQ-28 · Catalog heading, filters and categories (JRN-3)

D-10.

- AC1: The "Live auctions" heading has a red live icon after it. The icon is decorative and has no name.
- AC2: On the heading's line, at the right, sit a **Filters** button with a sliders icon and a sort menu. The menu reads "Ending soon" by default and holds the five sorts of REQ-6 AC3.
- AC3: **Filters** opens a panel holding **Show** (status), lowest price and highest price, with **Apply** and **Clear filters**. The rules and messages of REQ-6 AC2 apply.
- AC4: While a filter in the panel is set, the button shows how many, such as "Filters · 1". The category chips are not counted, because they stay in view.
- AC5: The category row starts with "All items" and a grid icon. Each category has its own icon before its name. Unselected chips are light grey with no border, and the selected one is dark.
- AC6: The categories are Watches, Cameras, Design, Fashion, Cars, Music and Other, in that order. The Sell form's category list is the same list. Existing listings move as the "Categories" assumption says.
- AC7: Filters are closed when the page opens. At 740 pixels and below, **Filters** and the sort menu sit on one line under the heading, and the panel opens full width.
- AC8: A card's heart shows as a white circle about 36 pixels across, about 13 pixels in from the photo's corner. Its touch target stays 44 pixels (REQ-14 AC7).

### REQ-29 · The header as the founder drew it (all journeys)

D-11.

- AC1: The logo is a red slanted "L" mark followed by "Lotline", at every width. The link's name stays "Lotline".
- AC2: "Lotline" is large and bold, about 28 pixels at 1,200. The current page's red underline sits on the header's bottom rule.
- AC3: The first navigation item reads "Auctions". **Sell** stays in the navigation for signed-in users.
- AC4: **Verify a bid** has a shield icon before its name, in the header and the menu, once STR-36 shows it.
- AC5: The search field shows a "/" hint at its right. The hint is hidden from screen readers.
- AC6: Pressing "/" outside a text field puts the cursor in search. It does nothing inside a field or with a modifier key held.
- AC7: From 961 pixels, the search field fills the space between the navigation and the icons, up to 360 pixels. At 740 and below, the search icon opens the field with the cursor in it.
- AC8: The account button shows a down arrow after the initials. Accounts keep initials, not photos.

### REQ-31 · Endpoints stay compatible for one release (all journeys)

- AC1: A release's server keeps every endpoint, method, response status and response field of the previous release, accepts every value it accepted, and requires no new request field. A front end rolled back by one release keeps working.
- AC2: An endpoint, field or value is removed only in the release after the front end stops using it.
- AC3: A check fails the build when the server's published interface breaks AC1 against that of the last release. A deliberate break needs a written reason and a reviewer's approval in the same pull request.

### REQ-32 · A backup before every release (production)

D-14.

- AC1: Every release that changes any file takes a backup first, and waits until the backup is stored, not only releases that change the database.
- AC2: If the backup fails, the release stops before merging.
- AC3: A release with no changed file deploys nothing new and needs no backup.

## Out of scope

- Real money, payouts to sellers, shipping and taxes.
- Buy-it-now, reserve prices, sealed bids (planned for version 2) and currencies other than US dollars.
- Messages between users, disputes, returns and recommendations.
- Native mobile apps. The web app works on phones.
- Catching a seller who bids through a second account, beyond what the public log lets others spot.
- Bulk listing, seller storefronts and ads.
- The demo's own features: **Restart demo**, simulated rival bids and records kept only on one device.
- Choosing a host and running the deployment. The founder does both.
- Publishing the pod-works scorecard, cost and pull requests, and running the live auction event with invited users. These are the founder's work around the app, not parts of it. The app writes each proof test's script and results, failures included, to `proof/results/`, and the founder publishes that folder as written (D-16).
- White text on the red **View auction** button (phase 2 REQ-30). Every red button keeps dark text, because white on `#F44223` is 3.7:1 and REQ-14 AC7 asks for 4.5:1 (D-12).
- Recording the device each session was signed in from (phase 2 REQ-33). Nothing uses it, and it would add personal data the privacy table does not list (D-15).
- Photographs for the sample lots, and a sample Fashion lot. The sample lots keep their drawings unless the founder supplies photos the app may use (D-17).
- Push or text messages, account photos, a list of signed-in devices, and notification settings beyond REQ-7's.

**What verification cannot show:** that two accounts are not the same person, that the app accepted every bid it was sent (a refused bid leaves no entry, but the bidder sees the refusal), or that the people running the app never looked at a maximum.

## Must-haves

**Accounts.** Invite-only, with email and password (REQ-1). Sessions last up to 30 days.

**Data privacy**

| Data | Who can see it |
| --- | --- |
| Email | The user and admins |
| Display name, listings and ratings received as a seller | Everyone |
| Count of unpaid orders | Admins |
| Who wrote a rating | Admins (D-24). Never shown on public profiles |
| Notices (the bell) | The user they are for |
| The support address | Anyone shown a refused bid |
| Bids | Everyone, but only as Bidder 1, Bidder 2 and so on in each auction's log |
| Maximum bids | Only the bidder until the close, then everyone under the bidder's pseudonym |
| Orders | The buyer and the seller |
| Invited email addresses | Admins, until the invite is used or expires |
| Card details | Never stored. The payment provider holds them. |
| Passwords | Never stored in readable form |

**Where it runs.** One web app for users in the United States, with staging and production kept apart. No host is chosen. The founder handles deployment, so the app must not depend on one host's features.

**What production-ready means here.** REQ-16 is met, every REQ-17 test passes, and every closed auction passes verification. The uptime target is 99.5% a month during the pilot. The app supplies the health check, alerts, backup, restore and rollback steps, and the founder's deployment runs them.

Before launch the founder signs a launch checklist with four items: no proof test fails, every closed auction verifies (the command of REQ-16 AC11), staging and production are kept apart, and the deployment is set up for 99.5% uptime (D-18).

## Assumptions

**For the founder to confirm** (each is built as recommended unless you say otherwise)

- Leader's raise: REQ-3's price rule and "the leader can raise their maximum without raising the price" clash in one case. If the leader's old maximum was holding the price below a full increment, raising it lets the price move up to that full increment. Example: maximums of $104 and $103 give a price of $104; raising $104 to $200 makes it $108. Recommended, because the result can then be recomputed from the maximums alone. The review step warns every leader whose own maximum equals the current price once another bidder has bid, so whether the warning shows does not depend on any rival's maximum. It names a cap that does not depend on any rival either: one increment at the current price ("may move the price up by as much as $5" at $104), never the exact rise, which would reveal the runner-up's maximum. A leader at $105 against a rival at exactly $100 is warned too, though raising would leave the price at $105. Because the warning may show when nothing would move, its words are only "Raising your maximum may move the price up by as much as $5." and no longer say the old maximum "is holding the price down" (G-3, BUG-189). Please confirm these words.
- Maximums accept cents, because the $0.50 increment needs them. `idea/mockup-spec.md` says whole dollars.
- The first bid can equal the starting price.
- Once a listing is Live, its starting price, start time and length are locked even before the first bid, because the public log's first entry records them. To change them, cancel and list again.
- Changing a display name or email is not included. Add it? Recommended: later.
- Relisting an unsold or unpaid item in one step is not included; the seller lists it again. Add it? Recommended: later.
- An Unpaid order is final: it cannot be paid later, and the item is not offered to the runner-up. Recommended for the first version.
- Suspended accounts can still sign in and pay, and their accepted bids stand (REQ-11 AC6).
- Account deletion waits until live bids, listings with bids and orders are settled (REQ-15 AC4).
- What happens to a suspended seller's listings? Recommended: Live ones continue, so their bidders are not affected, and Scheduled ones are cancelled. An admin can still remove a Live one.
- Admins cannot open orders, because your files do not ask for it. Add it? Recommended: later.
- Bidders can see their own maximum before the close. Your privacy table says "No one until the close", but your mockup spec shows bidders their own.
- A password reset signs the account out everywhere. Recommended, in case someone else knew the old password.
- A removed listing's emails give no reason either, to the bidders or to the seller, because D-22 keeps the reason in the admin log only. Tell the seller the reason by email? Recommended: no for now, since the reason field is free text.
- A bid sent after the bidder's session has ended sends them to sign in, and is not a refusal, so it offers no report (REQ-18). Recommended, because nothing was refused: the bid was never placed, and signing in again lets them send it.
- More than 20 unseen notices: opening the panel marks the older ones beyond the 20 shown as seen too, because only the 20 newest are kept (REQ-23 AC5 and AC6). Recommended, so the red dot never stays on for a notice the user cannot reach.

**Settled by the founder's phase 2 decisions (2026-12-23)**

- Categories (D-10): Watches, Cameras, Design, Fashion, Cars, Music and Other. Existing listings move: Furniture, Lighting and Art to Design; Audio and Instruments to Music; Bicycles and Other to Other; Watches, Cameras and Cars stay. Fashion starts empty.
- The saved file's shape (D-2): `code`, `start` and the current `price` are added; money stays in cents; the status word stays; `step` is not added; the entries stay one list.
- Kept as the app has them, recorded as departures from the originals (D-20): passwords also have a 128-character maximum, and the message gives both limits; a confirmation link opened in another browser asks for a sign-in first, so a link opened on another device does not sign that device in; listings have a required city and state; an auction whose end falls while the app is down closes as soon as it is back; emails use New York time; live standing follows at most 100 of a bidder's own lots.
- The engineering choices that differ from `idea/tech-spec.md` stay, and are recorded in `docs/spec.md` (D-21). None changes what a user sees.
- Primary buttons keep `#171719` text, including **View auction** (D-12).
- The bell's notices for sellers, watchers and payments may arrive within a minute (D-5); a bidder's own outbid, won and lost notices arrive within a second.
- Refused bids not named in REQ-18 AC1 follow its rule too: any refusal the server gives a sent bid offers the report.
- The phase 2 PRD's increment example "a bid from $995 to $1,000 changes 'Bids rise by $5' to '$25'" is wrong: from $500 the increment is $10. The fix for "Bids rise by" (BUG-190) tests $995 to $1,000 changing "$10" to "$25".

**Settled from the founder's files**

- The product is called Lotline.
- Maximums become public to everyone after the close, under pseudonyms.
- A leading bidder cannot lower their maximum.
- The extension stays at 2 minutes.
- Final fingerprints go to a public code repository, as the tech spec picks.
- Winners pay within 48 hours, the seller fee is 5%, and the numbers in REQ-16 are first-version targets.
- The tech spec chooses the payment provider. Only its test mode is used.

**Smaller choices**

- Listings have a location, because the mockup spec searches and shows it. The seller types it as city and state.
- The featured banner shows the three live auctions with the most bids. No one picks them by hand.
- The largest maximum is $1,000,000.
- The email typed at sign-up need not match the invited one.
- The email confirmation link works for 24 hours, and **Send again** makes a new one.
- Suspending or restoring an account and removing a rating need a reason, as removing a listing does.
- A cancelled listing keeps its page and cannot be reopened.
- The increment in the price rule is the one for the second-highest maximum.
- Payment emails go to both buyer and seller, and the seller can turn off the order unpaid email.
- Lot photos move with previous and next buttons, and zoom opens an enlarged view.
- The first admin is set up at deployment. Admins cannot make other admins or suspend themselves.
- The log's first entry gives the seller a marker for that auction, and the "no bids from the seller" check looks for it on every bid.
- Rating comments show the stars and the month, but neither the writer nor the lot. A writer's name beside the seller's sold lots could name a lot's winner (founder, 2026-12-20). Admins see the writer, because an admin removing an abusive rating needs to know whose it is (D-24).
- A payment made before the 48-hour deadline counts even if the provider reports it later.
- A cancelled auction never reveals its maximums, because there is no result to check.
- An Unsold result runs only the two checks a log with no bids can fail: entries unbroken and in order, and the rules give no winner. The other three have nothing to check (REQ-10 AC9).
- Admins see the bell too, because an admin account can also bid and sell (REQ-23 AC1).
- Lots keep the mockup spec's dialog, and opening a lot's web address shows the same dialog over the catalog.
- Dark colours are ours, derived from the founder's light ones. In the light setting the founder's colours are used as written.
- White text on `#F44223` has a contrast of only 3.7:1, so primary buttons use `#171719` text (kept by D-12). Small red text uses a darker red for the same reason.
- The app ships the Geist font itself. The mockup has no font file, so it falls back to the device's font where Geist is not installed.
- The backup and rollback proof tests run in a production-like setup until the founder has deployed.
