"""What can go wrong with a live connection. `main.py` turns each into a response."""

from app.refusals import Refusal


class LiveError(Refusal):
    """Any refusal with a live connection."""
