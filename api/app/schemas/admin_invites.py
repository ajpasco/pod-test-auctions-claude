from pydantic import AwareDatetime, BaseModel

from app.schemas.fields import Email


class InviteIn(BaseModel):
    email: Email


class InviteOut(BaseModel):
    email: str
    expires_at: AwareDatetime
