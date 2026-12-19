"""How the app says no. Each area's `errors.py` has a base class made from this one. `main.py`
handles the base, so a new refusal in an area needs no handler of its own."""

from typing import ClassVar


class Refusal(Exception):
    """Something the app will not do, and why. The person is shown `message`."""

    status: ClassVar[int] = 400
    code: ClassVar[str]
    message: str
    # The form field the message belongs beside, when there is one.
    field: ClassVar[str | None] = None

    def __init__(
        self, message: str | None = None, *, fields: dict[str, str] | None = None
    ) -> None:
        """`message` replaces the class's own when it has to name an amount. `fields` gives each
        wrong field its message when there can be several."""
        if message is not None:
            self.message = message
        elif fields:
            self.message = next(iter(fields.values()))
        self.fields = fields or ({self.field: self.message} if self.field else {})
        super().__init__(self.code)
