from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.accounts.errors import NameNotAllowed
from app.accounts.names import check_display_name
from app.schemas.fields import Email, NewPasswordIn, says


def _allowed(name: str) -> str:
    try:
        return check_display_name(name)
    except NameNotAllowed as error:
        raise ValueError from error


class InviteTokenIn(BaseModel):
    """The token of an invite link."""

    token: str = Field(max_length=200)


class SignUpIn(InviteTokenIn, NewPasswordIn):
    display_name: Annotated[
        str, AfterValidator(_allowed), says("Use 2 to 30 letters, numbers or spaces.")
    ]
    email: Email
