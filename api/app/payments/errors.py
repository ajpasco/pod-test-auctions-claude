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


class NotTheBuyer(PaymentsError):
    """The seller asked to pay for their own sale."""

    status = 403
    code = "not_the_buyer"
    message = "Only the buyer can pay for this order."


class OrderPaid(PaymentsError):
    status = 409
    code = "order_paid"
    message = "This order is already paid."


class OrderClosed(PaymentsError):
    """The 48 hours to pay have ended (REQ-8 AC9)."""

    status = 409
    code = "order_closed"
    message = "The 48 hours to pay have ended, so this order can't be paid now."


class PaymentsUnavailable(PaymentsError):
    """Stripe could not be reached, or gave no answer. Nothing was changed."""

    status = 503
    code = "payments_unavailable"
    # The shared message of web/lib/messages.ts (REQ-12 AC1).
    message = "That didn't go through. Try again."


class PaymentsStopped(PaymentsError):
    """The Stripe key points to another account or mode than the first (REQ-8 AC10). Nothing
    was changed. Not a 5xx, so the page shows this message, not the shared one."""

    status = 409
    code = "payments_stopped"
    message = (
        "Payments are stopped because the app's payment account changed. The team has been"
        " told. This order won't turn Unpaid while payments are stopped, and your time to pay"
        " moves on by the length of the stop."
    )


class BadSignature(PaymentsError):
    """A webhook call without Stripe's signature over its body."""

    status = 400
    code = "bad_signature"
    message = "The event's signature is missing or wrong."
