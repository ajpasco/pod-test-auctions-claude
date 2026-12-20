"""The one increment table, for every auction.

`web/lib/verify/increments.ts` holds the same table. `tests/vectors/` keeps the two equal.
"""

# The lowest amount each increment applies to, highest first. All in cents.
_STEPS = (
    (100_000_00, 500_00),
    (10_000_00, 100_00),
    (1_000_00, 25_00),
    (500_00, 10_00),
    (100_00, 5_00),
    (10_00, 1_00),
)
_BELOW_EVERY_STEP = 50


def increment(amount_cents: int) -> int:
    for lowest, step in _STEPS:
        if amount_cents >= lowest:
            return step
    return _BELOW_EVERY_STEP
