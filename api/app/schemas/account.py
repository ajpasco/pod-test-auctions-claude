from pydantic import BaseModel, Field


class DeleteAccountIn(BaseModel):
    password: str = Field(max_length=1000)
