"""The seller's fee (REQ-8 AC3)."""

# Of the final price.
FEE_PERCENT = 5


def fee_cents(price_cents: int) -> int:
    """5% of the price to the nearest cent, half a cent rounding up. Whole numbers only, so no
    float can round it the wrong way."""
    return (price_cents * FEE_PERCENT + 50) // 100


def split(price_cents: int) -> tuple[int, int]:
    """The fee and the amount owed to the seller, which add up to the price."""
    fee = fee_cents(price_cents)
    return fee, price_cents - fee
