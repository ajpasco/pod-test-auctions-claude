"""What can go wrong with an order or a payment. `main.py` turns each into a response."""

from app.refusals import Refusal


class PaymentsError(Refusal):
    """Any refusal with an order or a payment."""
