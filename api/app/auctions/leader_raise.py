"""The leader's-raise warning: what a leader is told when their own maximum holds the price down
(REQ-3, the PRD's "Leader's raise" assumption)."""

from collections.abc import Sequence

from app.auctions.increments import increment
from app.auctions.price import Maximum, standing


def raise_may_add(
    maximums: Sequence[Maximum], starting_price: int, number: int | None
) -> int | None:
    """When this bidder leads at their own maximum once a rival has bid, the most a raise may move the
    price: one increment at the current price. Neither the amount nor whether it shows depends on the
    runner-up's maximum, which either would reveal (BUG-133); the real rise is never more."""
    if number is None or not maximums:
        return None
    leader, price = standing(maximums, starting_price)
    others = [each.maximum_cents for each in maximums if each.bidder != number]
    if leader != number or not others:
        return None
    own = max(each.maximum_cents for each in maximums if each.bidder == number)
    return increment(price) if price == own else None
