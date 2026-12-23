"""What can go wrong with an order or a payment. `main.py` turns each into a response."""

from app.refusals import Refusal


class PaymentsError(Refusal):
    """Any refusal with an order or a payment."""


class OrderNotFound(PaymentsError):
    """There is no such order, or the person is neither its buyer nor its seller. It never says
    which (REQ-8 AC8)."""

    status = 404
    code = "order_not_found"
    message = "There's no such order."
