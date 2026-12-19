"""What can go wrong with an email. `main.py` turns each refusal into a response."""

from app.refusals import Refusal


class NotifyError(Refusal):
    """Any refusal with an email."""


class NotSent(Exception):
    """Postmark did not take the message, so it can be tried again."""


class OutcomeUnknown(Exception):
    """Postmark may or may not have taken the message, so it must not be sent again."""
