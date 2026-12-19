from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.fields import says


class RatingIn(BaseModel):
    stars: Annotated[int, Field(ge=1, le=5), says("Choose 1 to 5 stars.")]
    comment: Annotated[
        str, Field(max_length=500), says("Keep the comment to 500 characters.")
    ] = ""


class RatingOut(BaseModel):
    stars: int
    comment: str | None
