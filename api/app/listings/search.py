"""Text search over the catalog (REQ-6 AC1, REQ-16 AC4). It uses the listings' stored search vector
and its GIN index."""

from sqlalchemy import ColumnElement, cast, func, or_
from sqlalchemy.dialects.postgresql import REGCONFIG

from app.db.models import Listing

# Lot numbers are 32-bit, so a longer number cannot be one.
_LARGEST_LOT_NUMBER = 2**31 - 1


def matches(search: str) -> ColumnElement[bool] | None:
    """Listings with every word of the search in their title, description, category or location,
    or whose lot number it is. None for a search of only spaces, which is no search. Text with no
    words, such as `%` or quotes, matches nothing."""
    text = search.strip()
    if not text:
        return None
    query = func.plainto_tsquery(cast("english", REGCONFIG), text)
    words = Listing.search_vector.bool_op("@@")(query)
    if text.isascii() and text.isdigit() and int(text) <= _LARGEST_LOT_NUMBER:
        return or_(words, Listing.lot_number == int(text))
    return words
