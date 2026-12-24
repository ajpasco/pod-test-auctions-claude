from pydantic import BaseModel


class ErrorOut(BaseModel):
    """Every error the API explains. `code` never changes; `message` is shown to the person."""

    code: str
    message: str


class FieldErrorsOut(ErrorOut):
    """An error about what was typed: each wrong field's name, and the message beside it."""

    fields: dict[str, str]


class BidRefusedOut(ErrorOut):
    """A refused bid, with the address to report it to (REQ-18)."""

    support_email: str


class BidFieldsRefusedOut(FieldErrorsOut):
    """A refused bid about what was typed, with the address to report it to (REQ-18)."""

    support_email: str
