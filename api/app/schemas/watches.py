from pydantic import AwareDatetime

from app.schemas.lots import LotCardOut
from app.schemas.pages import ListPageOut


class WatchesOut(ListPageOut):
    lots: list[LotCardOut]
    # The database's clock, which countdowns follow.
    now: AwareDatetime
