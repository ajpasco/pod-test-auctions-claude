"""The price rule: who leads an auction, at what price, and what may be bid next.

`web/lib/verify/price.ts` holds the same rule. `tests/vectors/` keeps the two equal.
"""

from collections.abc import Sequence
from typing import NamedTuple

from app.auctions.errors import BelowStartingPrice, NoMaximums
from app.auctions.increments import increment


class Maximum(NamedTuple):
    """One accepted bid. `bidder` is the bidder's number in the auction."""

    bidder: int
    maximum_cents: int


class Standing(NamedTuple):
    leader: int
    price_cents: int


def standing(maximums: Sequence[Maximum], starting_price_cents: int) -> Standing:
    """The leader and the price after these bids, given in the order they were accepted."""
    if not maximums:
        raise NoMaximums
    if any(each.maximum_cents < starting_price_cents for each in maximums):
        raise BelowStartingPrice
    # The sort keeps equal maximums in order, so the earlier bid leads.
    ranked = sorted(maximums, key=lambda each: each.maximum_cents, reverse=True)
    leading = ranked[0]
    second = next((each for each in ranked if each.bidder != leading.bidder), None)
    if second is None:
        return Standing(leading.bidder, starting_price_cents)
    full_step = second.maximum_cents + increment(second.maximum_cents)
    return Standing(leading.bidder, min(full_step, leading.maximum_cents))


def lowest_next(
    maximums: Sequence[Maximum], starting_price_cents: int, bidder: int | None
) -> int:
    """The lowest maximum this bidder may enter next. `bidder` is None for someone with no bids."""
    if not maximums:
        return starting_price_cents
    price = standing(maximums, starting_price_cents).price_cents
    own = [each.maximum_cents for each in maximums if each.bidder == bidder]
    # A bidder must also go above their own highest maximum, which matters only to the leader.
    return max(price + increment(price), max(own, default=0) + 1)


def suggested_next(
    maximums: Sequence[Maximum], starting_price_cents: int, bidder: int | None
) -> int:
    """The maximum this bidder's field starts with: one increment above the higher of the price and
    their own highest (REQ-3 AC8)."""
    if not maximums:
        return starting_price_cents
    price = standing(maximums, starting_price_cents).price_cents
    own = [each.maximum_cents for each in maximums if each.bidder == bidder]
    highest = max(price, max(own, default=0))
    return highest + increment(highest)
