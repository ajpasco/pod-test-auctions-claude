"""Health and version, for health checkers and the release scripts. They sit outside /api."""

from typing import Any

from fastapi import APIRouter, Response

from app.dependencies import DbSession
from app.ops import health
from app.schemas.health import HealthOut, VersionOut
from app.settings import get_settings

public = APIRouter(tags=["health"])

FAILING: dict[int | str, dict[str, Any]] = {503: {"model": HealthOut}}


def answer(healthy: bool, response: Response) -> HealthOut:
    if healthy:
        return HealthOut(status="ok")
    response.status_code = 503
    return HealthOut(status="failing")


@public.get("/healthz", responses=FAILING)
async def read_health(db: DbSession, response: Response) -> HealthOut:
    return answer(await health.database_answers(db), response)


@public.get("/healthz/worker", responses=FAILING)
async def read_worker_health(db: DbSession, response: Response) -> HealthOut:
    return answer(await health.worker_is_alive(db), response)


@public.get("/version")
async def read_version() -> VersionOut:
    return VersionOut(commit=get_settings().release_commit)
