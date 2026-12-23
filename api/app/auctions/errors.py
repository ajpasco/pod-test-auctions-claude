"""What can go wrong with an auction or a bid. `main.py` turns each into a response."""

from app.refusals import Refusal


class AuctionsError(Refusal):
    """Any refusal with an auction or a bid."""


class AuctionNotFound(AuctionsError):
    status = 404
    code = "auction_not_found"
    message = "There's no such auction."


class OwnListing(AuctionsError):
    """The seller is bidding in their own auction."""

    status = 403
    code = "own_listing"
    message = "You can't bid on your own listing."


class BiddingNotOpen(AuctionsError):
    """The auction is still scheduled."""

    status = 409
    code = "bidding_not_open"
    message = "Bidding opens when the auction starts."


class AuctionEnded(AuctionsError):
    """The end has passed, or the auction was closed or cancelled."""

    status = 409
    code = "auction_ended"
    message = "This auction has ended."


class AuctionCancelled(AuctionsError):
    """A bid on a cancelled auction (REQ-4 AC3)."""

    status = 409
    code = "auction_cancelled"
    message = "This auction was cancelled."


class ListingHasBid(AuctionsError):
    """The seller is changing a listing whose auction has had its first bid (REQ-2 AC2)."""

    status = 409
    code = "listing_has_bid"
    message = "This auction has a bid, so it can't be changed."


class TooManyBids(AuctionsError):
    """One account has placed a minute's worth of bids (REQ-16 AC2)."""

    status = 429
    code = "too_many_bids"
    message = "You're bidding too fast. Wait a minute and try again."


class MaximumOutOfRange(AuctionsError):
    """The maximum is not an amount this bidder may enter now. Give it a message with the range."""

    status = 422
    code = "maximum_out_of_range"
    field = "maximum_cents"


class LimitReached(AuctionsError):
    """The lowest maximum allowed next is above the highest one allowed at all."""

    status = 422
    code = "limit_reached"
    message = "Bidding has reached the $1,000,000 limit, so no higher bid is possible."
    field = "maximum_cents"


class MaximumAlreadyHighest(AuctionsError):
    """The leader's own maximum is the highest one allowed."""

    status = 422
    code = "maximum_already_highest"
    message = "Your maximum is already $1,000,000, the highest allowed."
    field = "maximum_cents"


# The rest are mistakes in the app, never in what a person sent. So they are not refusals: they
# reach Sentry. Neither names an amount, because it could be a maximum.


class NoMaximums(Exception):
    """There is no leader or price before the first bid."""


class BelowStartingPrice(Exception):
    """A maximum is below the starting price, so it should never have been accepted."""


class ListingHasGaps(Exception):
    """A listing with no price or length was published, which its check should have refused."""


class WinnerHasNoAccount(Exception):
    """A sold auction's winner has no account to owe the order. Deleting an account with a live
    bid is refused, so this should never happen."""
