# STR-54: Proof tests for payments and privacy
Requirements: REQ-17, REQ-8, REQ-16
Visible: no
Product: no
Files: proof/payments/**, proof/access/**, proof/results/payments/**, proof/results/access/**
## What
- Repeated payment event: the same event sent three times, checked to the cent.
- Cross-account probes: one account tries to read and change another's listings, orders, email and settings on every endpoint that takes an ID.
- The probes are built from `openapi.json`, so a new endpoint cannot be missed.
- Both publish their script and results in `proof/results/`.
## Out of scope
The web security scan (STR-57).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| One payment event sent three times | edge | Recorded once; the fee and seller amount add up to the price |
| Three copies sent at the same moment | edge | Recorded once |
| Every probe as another account, a visitor and a suspended account | fails properly | Each refused, and the data is unchanged |
| Every admin endpoint as an ordinary account | fails properly | Refused |
| An endpoint in `openapi.json` with no probe | fails properly | The run fails and names it |
| Run both on a fresh clone | works | One command, with result files |
## Notes
Needs STR-5, STR-36, STR-38, STR-49, STR-50, STR-51 and STR-53.
