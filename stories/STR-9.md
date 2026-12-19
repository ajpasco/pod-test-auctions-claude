# STR-9: Read the admin log
Requirements: REQ-11
Visible: yes
Product: yes
Files: api/app/routers/admin_log.py, api/app/admin/log_view.py, api/app/seed/admin.py, api/tests/admin/test_admin_log.py, web/app/admin/log/**, web/components/admin-log/**, web/lib/features/admin.ts, web/e2e/admin-log.spec.ts
## What
- An admin opens [Admin log](../docs/mockup.html#a-log) and reads every admin action, newest first: what was done, to whom, why, by whom and when.
- An unused invite shows its address. Once it is used, the entry shows the new account's name. Once it expires, it shows "Invited someone" and that the address was erased.
- An entry about a deleted account shows "Deleted user".
- The page says entries can't be edited, and offers no way to do it.
## Out of scope
Actions not built yet. The page already knows how to word each kind, and each later story shows its own entry.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Open the log after two invites | works | Both entries, newest first, with admin and time |
| Invite unused, used and expired | edge | Address, new account's name, and "Invited someone" |
| Entry whose target account is deleted | edge | "Deleted user", and no name or email in the API's answer |
| Ordinary user or visitor opens it or calls the API | fails properly | Refused |
| PUT, PATCH or DELETE on an entry | fails properly | No such endpoint |
| No entries yet, and more than one page | edge | An empty state; pages with next and previous |
## Notes
Needs STR-7.
