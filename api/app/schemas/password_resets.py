from pydantic import BaseModel, Field

from app.schemas.fields import Email, NewPasswordIn


class PasswordResetIn(BaseModel):
    email: Email


class PasswordResetOut(BaseModel):
    """The same for every email, so it does not show which have accounts."""

    message: str


class ResetTokenIn(BaseModel):
    """The token of a reset link."""

    token: str = Field(max_length=200)


class NewPasswordWithTokenIn(ResetTokenIn, NewPasswordIn):
    """A new password, and the link that allows it."""
