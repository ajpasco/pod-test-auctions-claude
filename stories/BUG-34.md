# BUG-34: A taken name or email shows no message while another field is wrong

Severity: low
Category: prd
Status: fixed
Workaround: correct the malformed fields and submit again.

Found by: .pod/reports/STR-7-review-20261219T224818Z.md, finding 1

- Steps: on **Create your account**, type a taken display name and a malformed email, then submit.
- Expected: both messages at once, as in the mockup's `v-join-errors`.
- Actual: only the malformed field's message. The taken check (`api/app/accounts/sign_up.py:24`) runs after every field is well formed (`api/app/routers/sign_up.py:20`).

Fix: run the taken checks on each well-formed field, and answer with all the messages together.

To be fixed in STR-84 in final check step 3: the founder confirmed it for final check step 3 (2026-12-30 22:42 EST; Opus 5.6 for the founder, msg_c257b55973a7, under the final check card).

Fixed by PR #189 (STR-84), merged into batch/final-check as f6ecc5a: Create your account shows every message at once. QA saw "That name is taken. Try another." with "Enter an email like name@example.com.", and "That email already has an account. Sign in instead." with "Use 12 to 128 characters.", each pair together as v-join-errors draws them.
