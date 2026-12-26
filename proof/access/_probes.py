"""The cross-account probe of every endpoint in `api/openapi.json` (REQ-17 AC6, REQ-16).

Each endpoint has one entry, keyed "METHOD path" as the file gives it. `cross_account.py` fails and
names any endpoint of the file with no entry here, and any entry the file no longer has, so a new
endpoint cannot be missed.

What each kind expects of another account, a visitor and a suspended account:

- `owner`: only its owner may use it. Each is refused (401, 403 or 404) with the victim's IDs.
- `admin`: only an admin may use it. Each is refused.
- `public`: anyone may read it. Each is answered 200 with the victim's IDs.
- `own`: it acts only on the caller's own account. A visitor is refused; the others are answered.
- `open`: it needs no account. Anyone is answered.
- `everyone`: another account may use it on the victim's things, as the app is for that: bidding
  on their lot. A visitor and a suspended account are refused; another account's bid is not sent.

Every answer to every caller is searched for the victim's private values, and the victim's data is
compared before and after. A target names the victim's things that fill the path; an endpoint
without an ID has one empty target.
"""

from dataclasses import dataclass, field
from typing import Any, Literal

Kind = Literal["owner", "admin", "public", "own", "open", "everyone"]


@dataclass(frozen=True)
class Probe:
    kind: Kind
    # Each fills the path's IDs from the victim's things by name (see `cross_account.Victim`).
    targets: tuple[dict[str, str], ...] = ({},)
    body: dict[str, Any] | None = None
    query: dict[str, str] = field(default_factory=dict)
    why: str = ""


DRAFT = {"listing_id": "draft"}
LIVE = {"listing_id": "live"}
ORDER = {"order_id": "order"}
ACCOUNT = {"account_id": "account"}
REASON = {"reason": "Sent by the cross-account probe."}

PROBES: dict[str, Probe] = {
    # Accounts
    "POST /api/account/delete": Probe(
        "own",
        body={"password": "not-the-password-1"},
        why="Deletes only the caller's account, and needs its password.",
    ),
    "GET /api/me": Probe("own"),
    "GET /api/session": Probe("open", why="Says whether the caller is signed in."),
    "POST /api/auth/sign-in": Probe(
        "open",
        body={"email": "{victim_email}", "password": "not-the-password-1"},
    ),
    "POST /api/auth/sign-out": Probe("own", why="Ends only the caller's own session."),
    "POST /api/sign-up/check": Probe("open", body={"token": "made-up-invite"}),
    "POST /api/sign-up": Probe(
        "open",
        body={
            "token": "made-up-invite",
            "email": "{victim_email}",
            "display_name": "Probe",
            "password": "probe-password-1",
            "password_again": "probe-password-1",
        },
    ),
    "GET /api/email-confirmations": Probe("own"),
    "POST /api/email-confirmations": Probe("own"),
    "POST /api/email-confirmations/complete": Probe(
        "open", body={"token": "made-up-link"}
    ),
    "POST /api/email-confirmations/resend": Probe(
        "open", body={"token": "made-up-link"}
    ),
    "POST /api/password-resets": Probe("open", body={"email": "{victim_email}"}),
    "POST /api/password-resets/check": Probe("open", body={"token": "made-up-link"}),
    "POST /api/password-resets/complete": Probe(
        "open",
        body={
            "token": "made-up-link",
            "password": "probe-password-1",
            "password_again": "probe-password-1",
        },
    ),
    "GET /api/email-settings": Probe("own"),
    "PUT /api/email-settings": Probe(
        "own",
        body={
            "outbid": True,
            "ending_soon": True,
            "lost": True,
            "unsold": True,
            "payment_received": True,
            "order_unpaid": True,
        },
        why="Saves only the caller's own settings.",
    ),
    "GET /api/profiles/{account_id}": Probe("public", targets=(ACCOUNT,)),
    # Admin
    "POST /api/admin/accounts/search": Probe(
        "admin", body={"search": "{victim_email}", "page": 1}
    ),
    "POST /api/admin/accounts/{account_id}/suspend": Probe(
        "admin", targets=(ACCOUNT,), body=REASON
    ),
    "POST /api/admin/accounts/{account_id}/restore": Probe(
        "admin", targets=(ACCOUNT,), body=REASON
    ),
    "POST /api/admin/invites": Probe(
        "admin", body={"email": "probe-invite@example.com"}
    ),
    "GET /api/admin/listings": Probe("admin", query={"search": "{draft_title}"}),
    "POST /api/admin/listings/{listing_id}/remove": Probe(
        "admin", targets=(LIVE,), body=REASON
    ),
    "GET /api/admin/log": Probe("admin"),
    "GET /api/admin/accounts/{account_id}/ratings": Probe("admin", targets=(ACCOUNT,)),
    "POST /api/admin/ratings/{rating_id}/remove": Probe(
        "admin", targets=({"rating_id": "rating"},), body=REASON
    ),
    # Drafts and photos
    "POST /api/listing-drafts": Probe("own", why="Starts the caller's own draft."),
    "GET /api/listing-drafts/{listing_id}": Probe("owner", targets=(DRAFT,)),
    "PUT /api/listing-drafts/{listing_id}": Probe(
        "owner",
        targets=(DRAFT,),
        body={
            "title": "Changed by another account",
            "description": "Changed by another account.",
            "category": "Other",
            "location": "Portland, OR",
            "starting_price_cents": 100_00,
            "length_days": 1,
            "starts_at": None,
        },
    ),
    "GET /api/listing-drafts/{listing_id}/preview": Probe("owner", targets=(DRAFT,)),
    "POST /api/listing-drafts/{listing_id}/publish": Probe("owner", targets=(DRAFT,)),
    "GET /api/listings/{listing_id}/photos": Probe("owner", targets=(DRAFT, LIVE)),
    "POST /api/listings/{listing_id}/photos": Probe(
        "owner",
        targets=(DRAFT, LIVE),
        body={"content_type": "image/jpeg", "size_bytes": 1000},
    ),
    "POST /api/listings/{listing_id}/photos/{photo_id}/uploaded": Probe(
        "owner", targets=({"listing_id": "draft", "photo_id": "upload_photo"},)
    ),
    "DELETE /api/listings/{listing_id}/photos/{photo_id}": Probe(
        "owner",
        targets=(
            {"listing_id": "draft", "photo_id": "draft_photo"},
            {"listing_id": "draft", "photo_id": "upload_photo"},
            {"listing_id": "live", "photo_id": "live_photo"},
        ),
    ),
    # Listings
    # A draft is read through /api/listing-drafts; these are for a published listing.
    "GET /api/listings/{listing_id}": Probe("owner", targets=(LIVE,)),
    "PUT /api/listings/{listing_id}": Probe(
        "owner",
        targets=(LIVE,),
        body={
            "title": "Changed by another account",
            "description": "Changed by another account.",
            "category": "Other",
            "location": "Portland, OR",
            "starting_price_cents": 100_00,
            "length_days": 1,
            "starts_at": None,
        },
    ),
    "POST /api/listings/{listing_id}/cancel": Probe("owner", targets=(LIVE,)),
    "GET /api/my-listings": Probe("own"),
    "GET /api/featured": Probe("open"),
    "GET /api/lots": Probe("open", query={"search": "{draft_title}"}),
    "GET /api/lots/{lot_number}": Probe(
        "public", targets=({"lot_number": "live_lot"},)
    ),
    # Auctions, bids and logs
    "GET /api/auctions/{auction_id}/log": Probe(
        "public", targets=({"auction_id": "live_auction"},)
    ),
    "GET /api/auctions/{auction_id}/log/file": Probe(
        "public", targets=({"auction_id": "live_auction"},)
    ),
    "POST /api/auctions/{auction_id}/bids": Probe(
        "everyone",
        targets=({"auction_id": "live_auction"},),
        body={"maximum_cents": 200_00, "client_token": "{token}"},
    ),
    "GET /api/my-bids": Probe("own"),
    "GET /api/receipts": Probe("own"),
    "GET /api/receipts/{code}": Probe("public", targets=({"code": "receipt"},)),
    "POST /api/live-tickets": Probe("own"),
    "GET /api/watches": Probe("own"),
    # The caller's own watch; the next entry takes it off again, so nothing of anyone's changes.
    "PUT /api/auctions/{auction_id}/watch": Probe(
        "own", targets=({"auction_id": "live_auction"},)
    ),
    "DELETE /api/auctions/{auction_id}/watch": Probe(
        "own", targets=({"auction_id": "live_auction"},)
    ),
    # Orders and payments
    "GET /api/orders/{order_id}": Probe("owner", targets=(ORDER,)),
    "POST /api/orders/{order_id}/payment": Probe("owner", targets=(ORDER,)),
    "POST /api/orders/{order_id}/payment/check": Probe("owner", targets=(ORDER,)),
    "POST /api/orders/{order_id}/rating": Probe(
        "owner", targets=(ORDER,), body={"stars": 1, "comment": "Sent by the probe."}
    ),
    "POST /api/stripe/webhook": Probe(
        "open", why="Stripe's events; refused without its signature."
    ),
    # Health
    "GET /healthz": Probe("open"),
    "GET /healthz/worker": Probe("open"),
    "GET /version": Probe("open"),
}


def endpoints(openapi: dict[str, Any]) -> list[str]:
    """Every operation in an OpenAPI document, as "METHOD path"."""
    methods = {"get", "put", "post", "delete", "patch", "head", "options", "trace"}
    return [
        f"{method.upper()} {path}"
        for path, operations in openapi.get("paths", {}).items()
        for method in operations
        if method in methods
    ]


def missing(openapi: dict[str, Any]) -> tuple[list[str], list[str]]:
    """The endpoints with no probe, and the probes of endpoints the document no longer has."""
    found = endpoints(openapi)
    return [name for name in found if name not in PROBES], [
        name for name in PROBES if name not in found
    ]
