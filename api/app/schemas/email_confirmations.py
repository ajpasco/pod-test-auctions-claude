from pydantic import BaseModel, Field


class ConfirmationTokenIn(BaseModel):
    """The token of a confirmation link."""

    token: str = Field(max_length=200)
