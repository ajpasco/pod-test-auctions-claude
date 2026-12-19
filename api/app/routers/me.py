"""The signed-in account."""

from fastapi import APIRouter, Depends

from app.accounts import profiles
from app.dependencies import CurrentUser, current_user
from app.schemas.errors import ErrorOut
from app.schemas.me import MeOut

router = APIRouter(
    prefix="/api/me",
    tags=["me"],
    dependencies=[Depends(current_user)],
    responses={401: {"model": ErrorOut}},
)


@router.get("")
async def read_me(user: CurrentUser) -> MeOut:
    return MeOut.model_validate(profiles.own_profile(user))
