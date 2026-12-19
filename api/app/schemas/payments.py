from typing import Literal

from pydantic import BaseModel


class CheckoutOut(BaseModel):
    """The payment provider's page, where the card is entered."""

    url: str


class PaymentOut(BaseModel):
    """How a payment stands once the buyer is back from the provider's page."""

    state: Literal["confirming", "paid", "not_paid"]
