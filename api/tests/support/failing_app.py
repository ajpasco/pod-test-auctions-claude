"""The real app with two more routes that fail, for the test of what errors and logs hold."""

from typing import Annotated

from fastapi import Body, Depends
from sqlalchemy import insert

from app.db.models import User
from app.dependencies import DbSession, current_user
from app.main import app


@app.post("/api/test/fail", dependencies=[Depends(current_user)])
async def fail(details: Annotated[dict[str, object], Body()]) -> None:
    held = dict(details)
    raise RuntimeError(f"failed on purpose with {len(held)} values")


@app.post("/api/test/fail-in-database", dependencies=[Depends(current_user)])
async def fail_in_database(
    details: Annotated[dict[str, str], Body()], db: DbSession
) -> None:
    await db.execute(
        insert(User).values(email=details["email"], display_name=details["password"])
    )
