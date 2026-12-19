# STR-12: Chained log, fingerprints and seals
Requirements: REQ-10
Visible: no
Product: no
Files: api/app/log/entries.py, api/app/log/fingerprints.py, api/app/log/seals.py, api/app/log/errors.py, api/tests/log/test_chain.py, web/lib/verify/fingerprints.ts, web/lib/verify/seals.ts, web/lib/verify/types.ts, web/tests/fingerprints.test.ts, tests/vectors/fingerprints.json, tests/vectors/seals.json
## What
- `app/log/` adds an entry to an auction's log: kind, data, the fingerprint of the entry before it and its own fingerprint, in order and with no gaps.
- A fingerprint is the SHA-256 of the entry's canonical JSON, as the spec defines it. The first entry's previous fingerprint is 64 zeros.
- A seal is the SHA-256 of the maximum in cents, a colon and a 32-byte random salt in hex. The salt is stored encrypted with `SEAL_KEY`.
- A receipt code is the bid number, a hyphen and the first 12 characters of the entry's fingerprint.
- `web/lib/verify/` computes the same values with Web Crypto. Both sides run the shared vectors.
## Out of scope
Writing real auction events (STR-14, STR-23, STR-24, STR-27, STR-32) and the checks a person runs (STR-33).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| The shared vectors in pytest and in Node | works | The same fingerprints, seals and receipt codes |
| A reason with accented letters, quotes and an emoji | edge | Python and JavaScript agree |
| Keys given in another order | edge | The same fingerprint |
| A fraction or an unknown kind as data | fails properly | Refused before anything is written |
| Two writers add to one auction at once | edge | Two entries in sequence with an unbroken chain |
| Add an entry without holding the auction's lock | fails properly | Refused |
| Read a stored salt | edge | It is encrypted, and a wrong `SEAL_KEY` fails with a named error |
## Notes
Needs STR-1.
Saved field names follow `idea/lotline-1268.json`; its own values cannot be reproduced.
