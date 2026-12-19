"""Who is signed in."""

from fastapi import APIRouter, Depends

from app.accounts import csrf
from app.dependencies import CurrentUser, SessionToken, current_user
from app.schemas.session import SessionOut

router = APIRouter(
    prefix="/api/session", tags=["session"], dependencies=[Depends(current_user)]
)


@router.get("")
async def read_session(
    user: CurrentUser, session_token: SessionToken = None
) -> SessionOut:
    return SessionOut(
        account_id=user.id,
        display_name=user.display_name or "",
        is_admin=user.is_admin,
        email_confirmed=user.email_confirmed_at is not None,
        is_suspended=user.suspended_at is not None,
        csrf_token=csrf.token_for(session_token or ""),
    )
