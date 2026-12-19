"""Values that several request models take, each with the PRD's rule and message for it."""

from typing import Annotated, Any

from pydantic import (
    BaseModel,
    Field,
    ValidationError,
    WrapValidator,
    model_validator,
)
from pydantic_core import PydanticCustomError
from pydantic_core.core_schema import ValidatorFunctionWrapHandler


def says(message: str) -> WrapValidator:
    """Gives a field one message, whatever is wrong with its value. Put it last."""

    def check(value: Any, handler: ValidatorFunctionWrapHandler) -> Any:
        try:
            return handler(value)
        except ValidationError:
            raise PydanticCustomError("refused", "{text}", {"text": message}) from None

    return WrapValidator(check)


# A row's ID or a lot number in an address. A longer number would be an error in the database.
Id = Annotated[int, Field(ge=1, le=2**63 - 1)]

# PostgreSQL text cannot hold a zero byte.
Email = Annotated[
    str,
    Field(max_length=254, pattern=r"^[^\s@\x00]+@[^\s@.\x00]+(\.[^\s@.\x00]+)+$"),
    says("Enter an email like name@example.com."),
]
Reason = Annotated[
    str,
    Field(max_length=500, pattern=r"\S"),
    says("Give a reason of up to 500 characters."),
]


class NewPasswordIn(BaseModel):
    """A new password, typed twice."""

    password: Annotated[
        str,
        Field(min_length=12, max_length=128),
        says("Use at least 12 characters."),
    ]
    password_again: Annotated[str, says("The passwords don't match.")]

    @model_validator(mode="before")
    @classmethod
    def _same(cls, data: Any) -> Any:
        """Refuses a second password that is empty or differs, even when the first is wrong too."""
        if isinstance(data, dict):
            again = data.get("password_again")
            if not again or again != data.get("password"):
                return {**data, "password_again": None}
        return data


class ReasonIn(BaseModel):
    """Why an admin did something. It is kept for good, so it names nobody."""

    reason: Reason
