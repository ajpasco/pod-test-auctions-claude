from typing import Literal

from pydantic import BaseModel


class HealthOut(BaseModel):
    status: Literal["ok", "failing"]


class VersionOut(BaseModel):
    commit: str
