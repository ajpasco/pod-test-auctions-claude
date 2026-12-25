"""Rating the seller of a paid order. Only its buyer can (founder, 2026-12-21)."""

from fastapi import APIRouter, Depends

from app.accounts import ratings
from app.dependencies import (
    CurrentUser,
    DbSession,
    csrf_check,
    current_user,
    require_not_suspended,
)
from app.schemas.fields import Id
from app.schemas.ratings import RatingIn, RatingOut

router = APIRouter(
    prefix="/api/orders/{order_id}/rating",
    tags=["ratings"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "",
    status_code=201,
    dependencies=[Depends(require_not_suspended), Depends(csrf_check)],
)
async def rate(
    order_id: Id, rating: RatingIn, db: DbSession, user: CurrentUser
) -> RatingOut:
    # The buyer's rating of the seller, once the order is paid. It can't be changed after. A
    # comment rather than a docstring, which would change api/openapi.json.
    given = await ratings.rate(db, order_id, user, rating.stars, rating.comment)
    return RatingOut(stars=given.stars, comment=given.comment)
