from typing import Annotated, Any

from pydantic import BaseModel, Field, ValidationError, WrapValidator
from pydantic_core.core_schema import ValidatorFunctionWrapHandler

_MOST = 1_000_000


def _or_first(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
    try:
        return handler(value)
    except ValidationError as error:
        is_past_most = error.errors()[0]["type"] == "less_than_equal"
        return _MOST if is_past_most else 1


# A page number that is not one reads as the first page, and one too high as the highest.
Page = Annotated[int, Field(ge=1, le=_MOST), WrapValidator(_or_first)]


class PageOut(BaseModel):
    """Which page of a list this is, of how many. An empty list has one page."""

    page: int
    pages: int
