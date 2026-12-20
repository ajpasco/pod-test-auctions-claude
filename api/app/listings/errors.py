"""What can go wrong with a listing. `main.py` turns each into a response."""

from app.refusals import Refusal


class ListingsError(Refusal):
    """Any refusal with a listing."""


class DraftNotFound(ListingsError):
    """There is no such draft, or it is another account's. It never says which."""

    status = 404
    code = "draft_not_found"
    message = "That draft isn't in your account."


class PhotoNotFound(ListingsError):
    """The draft has no such photo."""

    status = 404
    code = "photo_not_found"
    message = "That photo isn't in your draft."


class TooManyPhotos(ListingsError):
    status = 409
    code = "too_many_photos"
    message = "Add 1 to 8 photos."
