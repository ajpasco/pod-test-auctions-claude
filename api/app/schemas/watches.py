from pydantic import BaseModel

from app.schemas.lots import LotCardOut


class WatchesOut(BaseModel):
    lots: list[LotCardOut]
