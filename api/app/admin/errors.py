"""What can go wrong with an admin's action. `main.py` turns each into a response."""

from app.refusals import Refusal


class AdminError(Refusal):
    """Any refusal with an admin's action."""


class ListingNotFound(AdminError):
    """No published listing has this ID. A draft is not a listing yet."""

    status = 404
    code = "listing_not_found"
    message = "That listing isn't there."
