from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field

from app.schemas.listing_photos import PhotoCopiesOut
from app.schemas.ratings import RatingOut

OrderStatus = Literal["awaiting_payment", "paid", "unpaid"]


class _OrderOut(BaseModel):
    id: int
    lot_number: int
    title: str
    photo: PhotoCopiesOut
    status: OrderStatus
    final_price_cents: int
    pay_by_at: AwareDatetime
    paid_at: AwareDatetime | None
    # The rating this person gave the other, if any.
    rating: RatingOut | None


class BuyerOrderOut(_OrderOut):
    """An order as its buyer sees it. It says nothing of the fee."""

    role: Literal["buyer"]
    seller_name: str
    # The Stripe key points to another account, so the order says why in place of Pay
    # (REQ-8 AC10).
    payments_stopped: bool
    # The seller deleted their account, so there is no one to rate (REQ-9 AC1, REQ-15 AC3).
    seller_deleted: bool


class SellerOrderOut(_OrderOut):
    role: Literal["seller"]
    buyer_name: str
    fee_cents: int
    seller_amount_cents: int


OrderOut = Annotated[BuyerOrderOut | SellerOrderOut, Field(discriminator="role")]
