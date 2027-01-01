"""What can go wrong with an account. `main.py` turns each into a response."""

from app.refusals import Refusal


class AccountsError(Refusal):
    """Any refusal about accounts, sessions and who may do what."""


class NotSignedIn(AccountsError):
    """There is no session, or it has ended."""

    status = 401
    code = "not_signed_in"
    message = "Sign in to continue."


class WrongCredentials(AccountsError):
    """The password is wrong or the email has no account. It never says which."""

    status = 401
    code = "wrong_credentials"
    message = "That email and password don't match."


class SignInPaused(AccountsError):
    """Too many wrong passwords for one email, whether or not it has an account."""

    status = 429
    code = "sign_in_paused"
    message = "Too many tries. Sign in again in 15 minutes, or reset your password."


class EmailNotConfirmed(AccountsError):
    status = 403
    code = "email_not_confirmed"
    message = "Confirm your email to bid or sell."


class AccountSuspended(AccountsError):
    status = 403
    code = "account_suspended"
    message = "Your account is suspended."


class AdminCannotBid(AccountsError):
    """No admin can create, change or delete a bid (REQ-11 AC2)."""

    status = 403
    code = "admin_cannot_bid"
    message = "Admins can't bid."


class NotAdmin(AccountsError):
    status = 403
    code = "not_admin"
    message = "Only an admin can do that."


class WrongOrigin(AccountsError):
    """The request did not come from the app's own pages."""

    status = 403
    code = "wrong_origin"
    message = "That didn't go through. Try again."


class WrongCsrfToken(AccountsError):
    """The request does not carry the token of the session that sent it."""

    status = 403
    code = "wrong_csrf_token"
    message = "That didn't go through. Try again."


class NameNotAllowed(AccountsError):
    """The display name breaks the rule for names."""

    status = 422
    code = "name_not_allowed"
    message = "Use 2 to 30 letters, numbers or spaces."
    field = "display_name"


class NameTaken(AccountsError):
    """Another account has the display name."""

    status = 409
    code = "name_taken"
    message = "That name is taken. Try another."
    field = "display_name"


class EmailTaken(AccountsError):
    """Another account has the email. Only someone with an invite is told."""

    status = 409
    code = "email_taken"
    message = "That email already has an account. Sign in instead."
    field = "email"


class InviteExpired(AccountsError):
    """The link's token matches no invite that can be used: it was used, expired or made up."""

    status = 410
    code = "invite_expired"
    message = "This invite link has been used or has expired. Ask for a new one."


class ConfirmationExpired(AccountsError):
    """The link's token matches no confirmation that can be used: it was used, expired or made up."""

    status = 410
    code = "confirmation_expired"
    message = "This confirmation link has been used or has expired."


class TooManyConfirmations(AccountsError):
    """One account has asked for an hour's worth of confirmation emails."""

    status = 429
    code = "too_many_confirmations"
    message = "You've asked for 5 links in an hour. Try again later."


class ResetExpired(AccountsError):
    """The link's token matches no password reset that can be used: it was used, expired or made
    up."""

    status = 410
    code = "reset_expired"
    message = "This link has expired"


class HasAccount(AccountsError):
    """The person to invite has joined already."""

    status = 409
    code = "has_account"
    message = "That person already has an account."
    field = "email"


class TooManyInvites(AccountsError):
    """One admin has sent a day's worth of invites (REQ-16 AC2)."""

    status = 429
    code = "too_many_invites"
    message = "You've sent 20 invites today. Try again tomorrow."


class AccountNotFound(AccountsError):
    """No account has this ID, or it was deleted. It never says which."""

    status = 404
    code = "account_not_found"
    message = "There's no such account."


class OnlyTheBuyerRates(AccountsError):
    """The seller rates no one (founder, 2026-12-21)."""

    status = 403
    code = "only_the_buyer_rates"
    message = "Only the buyer can rate this order."


class OrderNotPaid(AccountsError):
    """A rating waits for the payment (REQ-9 AC1)."""

    status = 409
    code = "order_not_paid"
    message = "You can rate the seller once the order is paid."


class SellerDeleted(AccountsError):
    """The seller deleted their account, so a rating would be kept against the shared "Deleted
    user" (REQ-9 AC1, REQ-15 AC3; BUG-254). Only a page opened before the deletion offers one."""

    status = 409
    code = "seller_deleted"
    message = "This seller deleted their account, so they can't be rated."


class AlreadyRated(AccountsError):
    """The buyer has rated this order, and a rating can't be changed (REQ-9 AC3)."""

    status = 409
    code = "already_rated"
    message = "You've rated this order. Ratings can't be changed."


class WrongPassword(AccountsError):
    """The password typed to delete the account is not the account's (REQ-15 AC2)."""

    status = 422
    code = "wrong_password"
    message = "That password isn't right."
    field = "password"


class AccountUnsettled(AccountsError):
    """Something must settle before the account can go: the message names each with its count
    (REQ-15 AC4)."""

    status = 409
    code = "account_unsettled"
    message = "Come back when they're settled."
