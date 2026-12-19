"""A small app with one route for each shared check. It has the real app's error handlers and
database, and none of its routes, so no story has to change these tests."""

from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Annotated

from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field
from sqlalchemy import update

from app.accounts.errors import AccountsError
from app.db.models import User
from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    limit_by_account,
    require_admin,
    require_confirmed_email,
    require_not_suspended,
)
from app.main import app as lotline
from app.main import lifespan
from app.ops.errors import NotAvailable
from app.schemas.fields import says


class TooMany(AccountsError):
    status = 429
    code = "too_many_tests"
    message = "Too many."


class FieldsIn(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=5), says("Enter a title.")]
    stars: Annotated[int, Field(ge=1, le=5), says("Choose 1 to 5 stars.")]


app = FastAPI(lifespan=lifespan, exception_handlers=dict(lotline.exception_handlers))


@app.get("/signed-in", dependencies=[Depends(current_user)])
@app.get("/confirmed", dependencies=[Depends(require_confirmed_email)])
@app.get("/not-suspended", dependencies=[Depends(require_not_suspended)])
@app.get("/admin", dependencies=[Depends(require_admin)])
async def read() -> str:
    return "passed"


@app.post("/change", dependencies=[Depends(csrf_check)])
async def change(db: DbSession, user: CurrentUser) -> str:
    await db.execute(
        update(User).where(User.id == user.id).values(emails_off=["changed"])
    )
    await db.commit()
    return "changed"


@app.post("/change-signed-out", dependencies=[Depends(csrf_check)])
async def change_signed_out() -> str:
    return "changed"


@app.post("/stub", dependencies=[Depends(current_user), Depends(csrf_check)])
async def stub() -> None:
    raise NotAvailable


@app.post("/fields")
async def read_fields(fields: FieldsIn) -> str:
    return fields.title


@app.get(
    "/limited",
    dependencies=[Depends(limit_by_account("tests", 3, timedelta(minutes=1), TooMany))],
)
async def limited() -> str:
    return "passed"


async def browser() -> AsyncIterator[AsyncClient]:
    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client
