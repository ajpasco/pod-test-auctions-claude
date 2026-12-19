from pydantic import AwareDatetime, BaseModel


class LiveTicketOut(BaseModel):
    """Works once, as the live connection's first message and never in an address."""

    ticket: str
    expires_at: AwareDatetime
