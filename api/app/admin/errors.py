"""What can go wrong with an admin's action. `main.py` turns each into a response."""

from app.refusals import Refusal


class AdminError(Refusal):
    """Any refusal with an admin's action."""


class ListingNotFound(AdminError):
    """No published listing has this ID. A draft is not a listing yet."""

    status = 404
    code = "listing_not_found"
    message = "That listing isn't there."


class AccountNotFound(AdminError):
    """No account has this ID, or it is deleted."""

    status = 404
    code = "account_not_found"
    message = "That account isn't there."


class OwnAccount(AdminError):
    """An admin cannot suspend themselves (PRD: Admins cannot make other admins or suspend
    themselves)."""

    status = 403
    code = "own_account"
    message = "You can't suspend your own account."


class RatingNotFound(AdminError):
    """No rating has this ID."""

    status = 404
    code = "rating_not_found"
    message = "That rating isn't there."
