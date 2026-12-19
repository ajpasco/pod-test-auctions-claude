"""What can go wrong with an auction or a bid. `main.py` turns each into a response."""

from app.refusals import Refusal


class AuctionsError(Refusal):
    """Any refusal with an auction or a bid."""
