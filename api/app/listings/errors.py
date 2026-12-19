"""What can go wrong with a listing. `main.py` turns each into a response."""

from app.refusals import Refusal


class ListingsError(Refusal):
    """Any refusal with a listing."""
