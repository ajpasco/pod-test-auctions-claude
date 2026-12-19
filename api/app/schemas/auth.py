from pydantic import BaseModel, Field


class SignInIn(BaseModel):
    # No rule of their own: a wrong one reads the same as one that does not match.
    email: str = Field(max_length=1000)
    password: str = Field(max_length=1000)
