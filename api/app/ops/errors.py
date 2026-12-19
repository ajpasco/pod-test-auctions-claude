"""What can go wrong with the running of the app. `main.py` turns each into a response."""

from app.refusals import Refusal


class OpsError(Refusal):
    """Any refusal with the running of the app."""


class NotAvailable(OpsError):
    """The endpoint or task is in place and its story is not built yet."""

    status = 501
    code = "not_available"
    message = "This is not available yet."
