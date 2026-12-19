from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.pages import Page, PageOut


class AccountSearchIn(BaseModel):
    """A display name or an email. It comes in the body, because addresses are logged."""

    search: Annotated[str, Field(max_length=254)] = ""
    page: Page = 1


class AdminAccountOut(BaseModel):
    id: int
    display_name: str
    email: str
    is_suspended: bool


class AdminAccountsOut(PageOut):
    accounts: list[AdminAccountOut]
