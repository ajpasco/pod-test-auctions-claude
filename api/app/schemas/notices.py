from pydantic import AwareDatetime, BaseModel

from app.schemas.fields import Id


class NoticeOut(BaseModel):
    id: int
    # The email kind it was written for, such as "outbid" (REQ-23 AC4).
    kind: str
    lot_number: int
    # The notice's words, naming the lot and the event.
    text: str
    at: AwareDatetime


class NoticesOut(BaseModel):
    # The 20 newest, newest first (REQ-23 AC5).
    notices: list[NoticeOut]
    # A listed notice is newer than the newest the panel has shown (REQ-23 AC2).
    has_new: bool


class NoticesSeenIn(BaseModel):
    # The newest notice the panel showed.
    id: Id
