from pydantic import AwareDatetime, BaseModel

from app.schemas.lots import LotCardOut


class WatchesOut(BaseModel):
    lots: list[LotCardOut]
    # The database's clock, which countdowns follow.
    now: AwareDatetime
