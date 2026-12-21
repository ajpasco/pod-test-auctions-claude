"""What can go wrong with a listing. `main.py` turns each into a response."""

from app.refusals import Refusal


class ListingsError(Refusal):
    """Any refusal with a listing."""


class LotNotFound(ListingsError):
    """No published lot has this number. It never says that a draft does."""

    status = 404
    code = "lot_not_found"
    message = "There's no such lot."


class DraftNotFound(ListingsError):
    """There is no such draft, or it is another account's. It never says which."""

    status = 404
    code = "draft_not_found"
    message = "That draft isn't in your account."


class ListingNotFound(ListingsError):
    """The seller has published no such listing. It never says whether another account has."""

    status = 404
    code = "listing_not_found"
    message = "That listing isn't in your account."


class TermsLocked(ListingsError):
    """The starting price, start or length of a listing that is Live is being changed (REQ-2 AC2)."""

    status = 409
    code = "terms_locked"
    message = (
        "The starting price, start time and length are fixed once a listing is live. "
        "To change them, cancel and list again."
    )


class PhotoNotFound(ListingsError):
    """The draft has no such photo."""

    status = 404
    code = "photo_not_found"
    message = "That photo isn't in your draft."


class TooManyPhotos(ListingsError):
    status = 409
    code = "too_many_photos"
    message = "Add 1 to 8 photos."


class TooFewPhotos(ListingsError):
    """The seller is removing the last ready photo of a published listing."""

    status = 409
    code = "too_few_photos"
    message = "Add 1 to 8 photos."


class DraftNotReady(ListingsError):
    """The draft has empty or wrong fields. Give it `fields`, with each one's message."""

    status = 422
    code = "draft_not_ready"


class ListingNotReady(ListingsError):
    """An edit has empty or wrong fields. Give it `fields`, with each one's message."""

    status = 422
    code = "listing_not_ready"
