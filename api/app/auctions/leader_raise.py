"""The leader's-raise warning: what a leader is told when their own maximum holds the price down
(REQ-3, the PRD's "Leader's raise" assumption)."""

from collections.abc import Sequence

from app.auctions.increments import increment
from app.auctions.price import Maximum, standing


def raise_may_add(
    maximums: Sequence[Maximum], starting_price: int, number: int | None
) -> int | None:
    """When this bidder leads and their own maximum keeps the price below a full increment over the
    next maximum, the most a raise may move the price: one increment at the current price. The exact
    rise would reveal the runner-up's sealed maximum (BUG-133), and it is never more than this."""
    if number is None or not maximums:
        return None
    leader, price = standing(maximums, starting_price)
    others = [each.maximum_cents for each in maximums if each.bidder != number]
    if leader != number or not others:
        return None
    second = max(others)
    return increment(price) if price < second + increment(second) else None
