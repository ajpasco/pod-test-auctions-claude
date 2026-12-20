from typing import Annotated, Any
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ValidationError, WrapValidator
from pydantic_core.core_schema import ValidatorFunctionWrapHandler


def _zero_when_wrong(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
    """Turns an amount that is not whole cents into 0. That is below every lot's minimum, so
    `bidding.place` refuses it with the lot's range, which is not known here."""
    try:
        return handler(value)
    except ValidationError:
        return 0


class BidIn(BaseModel):
    """A private maximum. A retry sends the same token and gets the first receipt back."""

    maximum_cents: Annotated[int, WrapValidator(_zero_when_wrong)]
    client_token: UUID


class BidOut(BaseModel):
    """The receipt of an accepted bid."""

    bid_number: int
    receipt_code: str
    maximum_cents: int
    price_cents: int
    bid_count: int
    is_leading: bool
    ends_at: AwareDatetime
    # Whether this bid came in the last two minutes and moved the end.
    extended: bool
