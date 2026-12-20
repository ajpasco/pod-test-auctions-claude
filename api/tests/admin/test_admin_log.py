"""An admin reads the admin log (REQ-11 AC3)."""

import os
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import csrf
from app.db.models import AdminAction, Auction, Invite, Listing, Order, Rating, User
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.support.servers import run

pytestmark = pytest.mark.anyio

PATH = "/api/admin/log"
EMAIL = "marcus.oyelaran@example.com"
WEEK = timedelta(days=7)
NOTHING = {
    "reason": None,
    "account_name": None,
    "lot_number": None,
    "invite_state": None,
    "invited_email": None,
}


async def add_admin(db: AsyncSession, name: str = "Dana Whitfield") -> User:
    user = await add_user(db, name)
    user.is_admin = True
    await db.commit()
    return user


@pytest.fixture
async def admin(db: AsyncSession) -> User:
    return await add_admin(db)


@pytest.fixture
async def headers(db: AsyncSession, admin: User) -> dict[str, str]:
    return await sign_in(db, admin)


async def add_action(
    db: AsyncSession, admin: User, action: str, **values: object
) -> AdminAction:
    line = AdminAction(admin_id=admin.id, action=action, **values)
    db.add(line)
    await db.commit()
    return line


async def add_invite(
    db: AsyncSession, admin: User, email: str | None, lasts: timedelta = WEEK
) -> Invite:
    line = await add_action(db, admin, "invite")
    made = Invite(email=email, admin_action_id=line.id, expires_at=func.now() + lasts)
    db.add(made)
    await db.commit()
    return made


async def use(db: AsyncSession, invite: Invite, account: User) -> None:
    invite.email = None
    invite.used_at = func.now()
    invite.new_user_id = account.id
    await db.commit()


async def add_rating(db: AsyncSession, rater: User, rated: User) -> Rating:
    """The sale behind the rating is written straight into its tables."""
    listing = Listing(seller_id=rated.id)
    db.add(listing)
    await db.flush()
    auction = Auction(
        listing_id=listing.id,
        status="sold",
        starts_at=func.now(),
        ends_at=func.now(),
        current_price_cents=100,
    )
    db.add(auction)
    await db.flush()
    order = Order(
        auction_id=auction.id,
        buyer_id=rater.id,
        seller_id=rated.id,
        final_price_cents=100,
        fee_cents=5,
        seller_amount_cents=95,
        pay_by_at=func.now(),
    )
    db.add(order)
    await db.flush()
    rating = Rating(order_id=order.id, rater_id=rater.id, rated_id=rated.id, stars=1)
    db.add(rating)
    await db.commit()
    return rating


async def delete(db: AsyncSession, user: User) -> None:
    """What deleting an account leaves: the row, with its personal fields cleared."""
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(
            email=None, display_name=None, password_hash=None, deleted_at=func.now()
        )
    )
    await db.commit()


async def read(
    client: AsyncClient, headers: dict[str, str], page: object = None
) -> dict[str, Any]:
    response = await client.get(
        PATH, headers=headers, params={} if page is None else {"page": str(page)}
    )
    assert response.status_code == 200
    found: dict[str, Any] = response.json()
    return found


async def entries(client: AsyncClient, headers: dict[str, str]) -> list[dict[str, Any]]:
    found = (await read(client, headers))["entries"]
    assert isinstance(found, list)
    return found


async def test_two_invites_are_listed_newest_first(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    other = await add_admin(db, "Omar Haddad")
    for who, email in ((admin, EMAIL), (other, "ines@example.com")):
        session = await sign_in(db, who)
        token = session["Cookie"].partition("=")[2]
        sent = await client.post(
            "/api/admin/invites",
            json={"email": email},
            headers={
                **session,
                "Origin": f"http://{os.environ['APP_HOST']}",
                "X-CSRF-Token": csrf.token_for(token),
            },
        )
        assert sent.status_code == 201

    lines = list(await db.scalars(select(AdminAction).order_by(AdminAction.id)))
    found = await read(client, headers)
    assert (found["page"], found["pages"]) == (1, 1)
    newest, oldest = found["entries"]
    times = [
        datetime.fromisoformat(each.pop("created_at")) for each in (newest, oldest)
    ]
    assert times == [lines[1].created_at, lines[0].created_at]
    waiting = NOTHING | {"action": "invite", "invite_state": "waiting"}
    assert newest == waiting | {
        "id": lines[1].id,
        "admin_name": "Omar Haddad",
        "invited_email": "ines@example.com",
    }
    assert oldest == waiting | {
        "id": lines[0].id,
        "admin_name": "Dana Whitfield",
        "invited_email": EMAIL,
    }


async def test_the_time_decides_the_order(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    now = datetime.now(UTC)
    days = {}
    for ago in (2, 3, 1):
        line = await add_action(
            db, admin, "invite", created_at=now - timedelta(days=ago)
        )
        days[line.id] = ago
    assert [days[each["id"]] for each in await entries(client, headers)] == [1, 2, 3]


async def test_an_invite_unused_used_and_expired(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    await add_invite(db, admin, EMAIL)
    used = await add_invite(db, admin, "invited@example.com")
    # The name is the account's, whatever address was invited.
    await use(db, used, await add_user(db, "Priya Raman"))
    # Its seventh day is over, but the sweep has not erased the address yet.
    await add_invite(db, admin, "late@example.com", timedelta(0))
    await add_invite(db, admin, None, -WEEK)
    # Used in time: the seven days passing later changes nothing.
    old = await add_invite(db, admin, None, -WEEK)
    await use(db, old, await add_user(db, "Theo Lind"))

    found = await client.get(PATH, headers=headers)
    assert [
        (each["invite_state"], each["account_name"], each["invited_email"])
        for each in found.json()["entries"]
    ] == [
        ("used", "Theo Lind", None),
        ("expired", None, None),
        ("expired", None, None),
        ("used", "Priya Raman", None),
        ("waiting", None, EMAIL),
    ]
    for secret in ("late@", "invited@", "priya.raman@", "theo.lind@"):
        assert secret not in found.text


async def test_every_kind_of_action_says_to_whom_and_why(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    theo = await add_user(db, "Theo Lind")
    owen = await add_user(db, "Owen Castellano")
    rating = await add_rating(db, owen, theo)
    listing = await db.get_one(Listing, 1)
    listing.lot_number = 1277
    await db.commit()
    await add_action(db, admin, "suspend", user_id=theo.id, reason="Twice.")
    await add_action(db, admin, "restore", user_id=theo.id, reason="Sent proof.")
    await add_action(
        db, admin, "remove_listing", listing_id=listing.id, reason="Unknown maker."
    )
    await add_action(
        db, admin, "remove_rating", rating_id=rating.id, reason="Personal insult."
    )

    found = await entries(client, headers)
    for each in found:
        assert each.pop("admin_name") == "Dana Whitfield"
        del each["id"], each["created_at"]
    assert found == [
        NOTHING
        | {
            "action": "remove_rating",
            "account_name": "Owen Castellano",
            "reason": "Personal insult.",
        },
        NOTHING
        | {
            "action": "remove_listing",
            "lot_number": 1277,
            "reason": "Unknown maker.",
        },
        NOTHING
        | {"action": "restore", "account_name": "Theo Lind", "reason": "Sent proof."},
        NOTHING
        | {"action": "suspend", "account_name": "Theo Lind", "reason": "Twice."},
    ]


async def test_a_deleted_account_is_never_named(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    gone = await add_user(db, "Owen Castellano")
    theo = await add_user(db, "Theo Lind")
    former = await add_admin(db, "Omar Haddad")
    rating = await add_rating(db, gone, theo)
    await add_action(db, admin, "suspend", user_id=gone.id, reason="Twice.")
    await add_action(db, admin, "remove_rating", rating_id=rating.id, reason="Rude.")
    await use(db, await add_invite(db, admin, "owen@example.com"), gone)
    await add_action(db, former, "restore", user_id=theo.id, reason="Sent proof.")
    await delete(db, gone)
    await delete(db, former)

    found = await client.get(PATH, headers=headers)
    assert [
        (each["action"], each["account_name"], each["admin_name"])
        for each in found.json()["entries"]
    ] == [
        ("restore", "Theo Lind", "Deleted user"),
        ("invite", "Deleted user", "Dana Whitfield"),
        ("remove_rating", "Deleted user", "Dana Whitfield"),
        ("suspend", "Deleted user", "Dana Whitfield"),
    ]
    for secret in ("owen", "castellano", "omar", "haddad", "@"):
        assert secret not in found.text.lower()


async def test_only_an_admin_can_read_it(
    client: AsyncClient, db: AsyncSession, admin: User
) -> None:
    await add_invite(db, admin, EMAIL)
    suspended = await add_admin(db, "Omar Haddad")
    suspended.suspended_at = func.now()
    await db.commit()
    for who, status, code in (
        ({}, 401, "not_signed_in"),
        (await sign_in(db, await add_user(db, "Theo Lind")), 403, "not_admin"),
        (await sign_in(db, suspended), 403, "account_suspended"),
    ):
        response = await client.get(PATH, headers=who)
        assert (response.status_code, response.json()["code"]) == (status, code)
        assert EMAIL not in response.text


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE", "POST"])
async def test_nothing_can_change_an_entry(
    client: AsyncClient, db: AsyncSession, admin: User, method: str
) -> None:
    line = (await add_invite(db, admin, EMAIL)).admin_action_id
    session = await sign_in(db, admin)
    allowed = {
        **session,
        "Origin": f"http://{os.environ['APP_HOST']}",
        "X-CSRF-Token": csrf.token_for(session["Cookie"].partition("=")[2]),
    }
    before = await every_row(db)
    for path, status in ((f"{PATH}/{line}", 404), (PATH, 405)):
        response = await client.request(
            method, path, headers=allowed, json={"reason": "Changed."}
        )
        assert response.status_code == status
    assert await every_row(db) == before


async def test_an_empty_log_has_one_empty_page(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    for page in (None, 1, 2):
        assert await read(client, headers, page) == {
            "page": 1,
            "pages": 1,
            "entries": [],
        }


async def test_24_entries_fill_a_page(
    client: AsyncClient, db: AsyncSession, admin: User, headers: dict[str, str]
) -> None:
    lines = [await add_action(db, admin, "invite") for _ in range(24)]
    found = await read(client, headers)
    assert found["pages"] == 1
    assert len(found["entries"]) == 24

    lines.append(await add_action(db, admin, "invite"))
    newest_first = [line.id for line in reversed(lines)]
    # An address past the end shows the last page, and one that is no number the first.
    for asked, page, ids in (
        (1, 1, newest_first[:24]),
        (2, 2, newest_first[24:]),
        (3, 2, newest_first[24:]),
        ("x", 1, newest_first[:24]),
    ):
        found = await read(client, headers, asked)
        assert (found["page"], found["pages"]) == (page, 2)
        assert [each["id"] for each in found["entries"]] == ids


async def test_the_sample_data_fills_the_log_once(
    client: AsyncClient, db: AsyncSession
) -> None:
    env = dict(os.environ)
    for script in ("bin/sample-admin", "bin/sample-data"):
        assert run(script, env=env).returncode == 0
    before = await every_row(db)
    assert run("bin/sample-data", env=env).returncode == 0
    assert await every_row(db) == before

    admin = await db.scalar(select(User).where(User.is_admin))
    assert admin
    found = await entries(client, await sign_in(db, admin))
    invites = {each["invite_state"] for each in found if each["action"] == "invite"}
    assert invites == {"waiting", "used", "expired"}
    assert "Deleted user" in {each["account_name"] for each in found}
    # The sample accounts can still do everything.
    assert not list(
        await db.scalars(select(User).where(User.suspended_at.is_not(None)))
    )
