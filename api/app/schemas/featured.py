from pydantic import BaseModel

from app.schemas.lots import LotCardOut


class FeaturedOut(BaseModel):
    """The live lots with the most bids, at most three."""

    lots: list[LotCardOut]
