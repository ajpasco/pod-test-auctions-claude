# STR-70: The bell lists your notices
Requirements: REQ-23, REQ-7, REQ-14
Visible: yes
Product: yes
Files: api/alembic/versions/**, api/app/db/models.py, api/app/notify/notices.py, api/app/notify/messages/**, api/app/routers/notices.py, api/app/routers/__init__.py, api/app/schemas/notices.py, api/app/main.py, api/app/accounts/deletion.py, api/tests/notify/test_notices.py, api/tests/test_migrations.py, api/openapi.json, web/lib/api/generated/**, web/lib/api/notices.ts, web/components/notice-bell/**, web/components/site-header/**, web/components/admin-header/**, web/components/icon/**, web/styles/tokens.css, web/e2e/notices.spec.ts
## What
- For a signed-in user, admins included, the header shows a bell named "Notifications" between search and the account button, or just before the account button where there is no search. Visitors see no bell.
- A red dot shows a notice not yet seen, and the name then reads "Notifications, new".
- [The panel](../docs/mockup.html#b-notices) lists the 20 newest notices, newest first, each naming the lot, the event and its time. Selecting one opens the lot. With none, it reads ["No notices yet."](../docs/mockup.html#b-notices-empty)
- It lists every auction event the app emails about: outbid, ending within the hour, won, lost, sold, unsold, order unpaid, payment received and listing removed, whatever the email settings. Invite, confirmation and reset emails are never listed.
- Opening the panel marks as seen every notice up to the newest it shows. A notice that arrives after that stays new.
- From 741 pixels the panel hangs from the bell, at most 480 pixels tall, and scrolls inside. At 740 and below it opens full width under the header. Escape closes it and returns focus to the bell.
- The page loads the list again when its tab regains focus and once a minute.
## Out of scope
Notices arriving over the live connection (STR-71). Notification settings beyond REQ-7's.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Signed in on the browse page, and on an admin page | works | The bell between search and the account button; just before the account button where there is no search |
| A visitor | edge | No bell |
| One unseen outbid notice | works | A red dot and the name "Notifications, new" |
| Open the panel | works | The notice names the lot, "Outbid" and its time; the dot goes |
| Select a notice | works | The affected lot opens |
| A notice written after the panel's list was read | edge | It stays new after the panel marks the others seen |
| 25 unseen notices | edge | The 20 newest show; opening marks all 25 as seen |
| Outbid email turned off | edge | The notice still shows |
| A confirmation or reset email for the user | edge | Never listed, and the dot stays off |
| Each kind: outbid, ending soon, won, lost, sold, unsold, order unpaid, payment received, listing removed | works | Each is listed |
| No notices | edge | "No notices yet." |
| `POST /api/notices/seen` with an older ID, or one past the user's newest | fails properly | The seen mark never moves back or past the user's own newest notice |
| Another account reads or marks someone's notices | fails properly | It gets and changes only its own |
| 1,200 pixels, then 390 | edge | Hung from the bell, at most 480 pixels tall and scrolling; then full width under the header |
| Escape | works | The panel closes and focus returns to the bell |
| A seller's sold notice with the tab hidden, then focused | works | It shows when the tab regains focus, or within a minute |
| A deleted account | edge | Its notice rows and seen mark are gone |
| The migration's downgrade | works | The column and index are dropped |
## Notes
Needs STR-41, STR-42, STR-44, STR-45, STR-48 and STR-51.
Each kind in `app/notify/messages/` says whether the bell lists it. `app/notify/notices.py` holds the one query, and `has_new` and the seen mark use its filter.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
