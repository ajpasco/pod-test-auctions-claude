from pydantic import BaseModel, Field

from app.schemas.fields import Email, NewPasswordIn


class PasswordResetIn(BaseModel):
    email: Email


class PasswordResetOut(BaseModel):
    """The same for every email, so it does not show which have accounts."""

    message: str


class NewPasswordWithTokenIn(NewPasswordIn):
    token: str = Field(max_length=200)
