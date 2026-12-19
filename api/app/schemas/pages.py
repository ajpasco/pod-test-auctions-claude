from typing import Annotated, Any

from pydantic import BaseModel, Field, ValidationError, WrapValidator
from pydantic_core.core_schema import ValidatorFunctionWrapHandler


def _or_first(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
    try:
        return handler(value)
    except ValidationError:
        return 1


# A page number that is not one reads as the first page.
Page = Annotated[int, Field(ge=1, le=1_000_000), WrapValidator(_or_first)]


class PageOut(BaseModel):
    """Which page of a list this is, of how many. An empty list has one page."""

    page: int
    pages: int
