# BUG-34: A taken name or email shows no message while another field is wrong

Severity: low
Category: prd
Workaround: correct the malformed fields and submit again.

Found by: .pod/reports/STR-7-review-20261219T224818Z.md, finding 1

- Steps: on **Create your account**, type a taken display name and a malformed email, then submit.
- Expected: both messages at once, as in the mockup's `v-join-errors`.
- Actual: only the malformed field's message. The taken check (`api/app/accounts/sign_up.py:24`) runs after every field is well formed (`api/app/routers/sign_up.py:20`).

Fix: run the taken checks on each well-formed field, and answer with all the messages together.
