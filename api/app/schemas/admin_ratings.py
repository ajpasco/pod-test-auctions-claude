from pydantic import AwareDatetime, BaseModel

from app.schemas.pages import PageOut


class AdminRatingOut(BaseModel):
    """A rating an admin can remove, with or without a comment."""

    id: int
    # Null once the writer deleted their account: it names no one, to an admin too (REQ-15 AC3).
    writer_name: str | None
    stars: int
    comment: str | None
    created_at: AwareDatetime


class AdminRatingsOut(PageOut):
    ratings: list[AdminRatingOut]
