from pydantic import BaseModel


class SessionOut(BaseModel):
    """Who is signed in, for the menus, and the token their changes must carry in an
    `X-CSRF-Token` header."""

    account_id: int
    display_name: str
    is_admin: bool
    email_confirmed: bool
    is_suspended: bool
    csrf_token: str
