"""What can go wrong with an admin's action. `main.py` turns each into a response."""

from app.refusals import Refusal


class AdminError(Refusal):
    """Any refusal with an admin's action."""
