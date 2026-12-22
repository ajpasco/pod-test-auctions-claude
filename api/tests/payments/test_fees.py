"""The seller's fee: 5% of the final price, to the nearest cent, half a cent up (REQ-8 AC3)."""

import pytest

from app.payments import fees


@pytest.mark.parametrize(
    ("price", "fee", "owed"),
    [
        # The PRD's own example.
        (780_00, 39_00, 741_00),
        # 50.5 cents rounds up.
        (10_10, 51, 9_59),
        # 51.5 cents rounds up too, so the rounding is not to the nearest even cent.
        (10_30, 52, 9_78),
        # 0.45 of a cent rounds down.
        (9, 0, 9),
        (1_00, 5, 95),
        (1_000_000_00, 50_000_00, 950_000_00),
    ],
)
def test_the_fee_and_the_amount_owed(price: int, fee: int, owed: int) -> None:
    assert fees.fee_cents(price) == fee
    assert fees.split(price) == (fee, owed)


@pytest.mark.parametrize("price", range(0, 100_01, 7))
def test_the_fee_and_the_amount_owed_add_up_to_the_price(price: int) -> None:
    fee, owed = fees.split(price)
    assert fee + owed == price
    # Never more than half a cent from 5%.
    assert abs(fee * 100 - price * 5) <= 50
