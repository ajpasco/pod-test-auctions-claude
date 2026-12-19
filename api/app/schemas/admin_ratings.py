from pydantic import AwareDatetime, BaseModel

from app.schemas.pages import PageOut


class AdminRatingOut(BaseModel):
    """A rating an admin can remove, with or without a comment."""

    id: int
    writer_name: str
    stars: int
    comment: str | None
    created_at: AwareDatetime


class AdminRatingsOut(PageOut):
    ratings: list[AdminRatingOut]
