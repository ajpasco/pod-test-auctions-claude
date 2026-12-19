from pydantic import BaseModel


class ErrorOut(BaseModel):
    """Every error the API explains. `code` never changes; `message` is shown to the person."""

    code: str
    message: str
