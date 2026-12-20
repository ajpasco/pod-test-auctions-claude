"""What can go wrong with an auction or a bid. `main.py` turns each into a response."""

from app.refusals import Refusal


class AuctionsError(Refusal):
    """Any refusal with an auction or a bid."""


# The rest are mistakes in the app, never in what a person sent. So they are not refusals: they
# reach Sentry. Neither names an amount, because it could be a maximum.


class NoMaximums(Exception):
    """There is no leader or price before the first bid."""


class BelowStartingPrice(Exception):
    """A maximum is below the starting price, so it should never have been accepted."""


class ListingHasGaps(Exception):
    """A listing with no price or length was published, which its check should have refused."""
