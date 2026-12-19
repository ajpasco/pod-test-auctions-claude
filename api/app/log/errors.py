"""What can go wrong with a bid log or a receipt. `main.py` turns each into a response."""

from app.refusals import Refusal


class LogError(Refusal):
    """Any refusal with a bid log or a receipt."""
