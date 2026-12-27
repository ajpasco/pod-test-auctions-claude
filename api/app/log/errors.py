"""What can go wrong with a bid log or a receipt. `main.py` turns each refusal into a response."""

from app.refusals import Refusal


class LogError(Refusal):
    """Any refusal with a bid log or a receipt."""


# The rest are mistakes in the app or its settings, never in what a person sent. So they are not
# refusals: they reach Sentry. None names a value, because it could be a maximum.


class NotCanonical(Exception):
    """The data has a value that Python and JavaScript could write differently."""


class UnknownKind(Exception):
    """The log has no such kind of entry."""


class LockNotHeld(Exception):
    """This transaction has not locked the auction's row."""


class WrongSealKey(Exception):
    """SEAL_KEY is not the key that encrypted this salt, or the stored salt is damaged."""


class CopyNotPublished(Exception):
    """GitHub could not be reached, or did not answer, so the public copy waits for another try."""


class TokenRefused(Exception):
    """GitHub refused FINGERPRINT_REPO_TOKEN, or it may not write FINGERPRINT_REPO."""


class LogNotFound(LogError):
    """No published lot has this auction. A draft has none."""

    status = 404
    code = "log_not_found"
    message = "There's no such lot."


class ReceiptNotFound(LogError):
    """No bid on a published lot has this receipt code (REQ-10 AC10)."""

    status = 404
    code = "receipt_not_found"
    message = "No receipt matches that code. Check it and try again."
