from pydantic import AwareDatetime, BaseModel

from app.schemas.lots import LotCardOut


class FeaturedOut(BaseModel):
    """The live lots with the most bids, at most three."""

    lots: list[LotCardOut]
    # The database's clock, which countdowns follow.
    now: AwareDatetime
