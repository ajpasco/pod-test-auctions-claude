from pydantic import BaseModel


class ErrorOut(BaseModel):
    """Every error the API explains. `code` never changes; `message` is shown to the person."""

    code: str
    message: str


class FieldErrorsOut(ErrorOut):
    """An error about what was typed: each wrong field's name, and the message beside it."""

    fields: dict[str, str]
