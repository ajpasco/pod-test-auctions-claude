"""What can go wrong with an email. `main.py` turns each into a response."""

from app.refusals import Refusal


class NotifyError(Refusal):
    """Any refusal with an email."""
