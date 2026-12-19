"""Rating the other side of a paid order."""

from fastapi import APIRouter, Depends

from app.dependencies import csrf_check, current_user, require_not_suspended
from app.ops.errors import NotAvailable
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
async def rate(order_id: Id, rating: RatingIn) -> RatingOut:
    raise NotAvailable
