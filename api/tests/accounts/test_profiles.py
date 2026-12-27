"""A public profile (REQ-15 AC1, REQ-9 AC2, REQ-8 AC4)."""

from datetime import UTC, datetime, timedelta
from itertools import count
from typing import Any
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auctions import bidding
from app.db.models import Auction, Listing, ListingPhoto, Order, Rating, User
from app.seed import accounts, ratings
from app.settings import get_settings
from tests.support.accounts import add_user, sign_in

pytestmark = pytest.mark.anyio

START = datetime(2026, 10, 1, 12, tzinfo=UTC)
_lot_numbers = count(5001)


async def publish(
    db: AsyncSession,
    seller: User,
    status: str,
    price_cents: int = 780_00,
    bid_count: int = 9,
    published_at: datetime = START,
) -> Auction:
    """A published listing with two photos, whose auction is in this state."""
    lot_number = next(_lot_numbers)
    listing = Listing(
        seller_id=seller.id,
        lot_number=lot_number,
        title=f"Lot {lot_number}",
        description="As new.",
        category="Audio",
        location="Minneapolis, MN",
        starting_price_cents=45_00,
        length_days=3,
        status="published",
        published_at=published_at,
    )
    db.add(listing)
    await db.flush()
    for position in (2, 1):
        small, medium, large = (
            f"photos/{lot_number}-{position}/{width}.webp" for width in (400, 800, 1600)
        )
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=position,
                upload_key=f"uploads/{lot_number}-{position}",
                checked_at=START,
                small_key=small,
                medium_key=medium,
                large_key=large,
            )
        )
        await db.flush()
    auction = Auction(
        listing_id=listing.id,
        status=status,
        starts_at=published_at,
        ends_at=published_at + timedelta(days=3),
        current_price_cents=price_cents,
        bid_count=bid_count,
    )
    db.add(auction)
    await db.commit()
    return auction


async def sale(
    db: AsyncSession, seller: User, buyer: User, status: str = "paid"
) -> Order:
    """A sold lot and its order, in this state."""
    auction = await publish(db, seller, "sold")
    order = Order(
        auction_id=auction.id,
        buyer_id=buyer.id,
        seller_id=seller.id,
        final_price_cents=780_00,
        fee_cents=39_00,
        seller_amount_cents=741_00,
        status=status,
        pay_by_at=auction.ends_at + timedelta(hours=48),
        paid_at=auction.ends_at + timedelta(hours=1) if status == "paid" else None,
    )
    db.add(order)
    await db.commit()
    return order


async def rate(
    db: AsyncSession,
    rater: User,
    rated: User,
    stars: int,
    comment: str | None,
    at: datetime,
    removed_by: User | None = None,
) -> Rating:
    order = await sale(db, rated, rater)
    rating = Rating(
        order_id=order.id,
        rater_id=rater.id,
        rated_id=rated.id,
        stars=stars,
        comment=comment,
        created_at=at,
        removed_by_id=removed_by.id if removed_by else None,
    )
    db.add(rating)
    await db.commit()
    return rating


async def profile(
    client: AsyncClient, user: User, headers: dict[str, str] | None = None
) -> dict[str, Any]:
    response = await client.get(f"/api/profiles/{user.id}", headers=headers)
    assert response.status_code == 200, response.text
    answer: dict[str, Any] = response.json()
    return answer


def copies(lot_number: int) -> dict[str, str]:
    base = get_settings().r2_public_base_url
    return {
        f"{size}_url": f"{base}/photos/{lot_number}-1/{width}.webp"
        for size, width in (("small", 400), ("medium", 800), ("large", 1600))
    }


async def lot_number(db: AsyncSession, auction: Auction) -> int:
    number = await db.scalar(
        select(Listing.lot_number).where(Listing.id == auction.listing_id)
    )
    assert number
    return number


async def test_a_visitor_reads_the_sample_sellers_profile(
    client: AsyncClient, db: AsyncSession
) -> None:
    await accounts.load(db)
    await db.commit()
    people = {
        user.email: user
        for user in await db.scalars(select(User).where(User.email.is_not(None)))
    }
    theo = people["theo@example.com"]
    live = await publish(db, theo, "live", 2_875_00, 19, START + timedelta(days=1))
    # The sample sales STR-32 and STR-43 bring, which sample ratings are given on.
    for buyer in ("maximiliana.f@example.com", "priya@example.com"):
        await sale(db, theo, people[buyer])
    # The second load changes nothing.
    for _ in range(2):
        await ratings.load(db)
        await db.commit()

    answer = await profile(client, theo)

    given = list(
        await db.scalars(
            select(Rating).where(Rating.rated_id == theo.id).order_by(Rating.id)
        )
    )
    assert len(given) == 2
    assert answer["display_name"] == "Theo Lindqvist"
    assert answer["rating_count"] == 2
    assert answer["average_stars"] == pytest.approx(
        sum(each.stars for each in given) / 2
    )
    # Only an admin sees it (REQ-8 AC4, BUG-112).
    assert "unpaid_order_count" not in answer
    assert answer["comments"]
    # A comment names no writer (REQ-9 AC2, BUG-110).
    assert all(
        set(each) == {"stars", "comment", "month"} for each in answer["comments"]
    )
    assert [each["status"] for each in answer["listings"]] == ["live", "sold", "sold"]
    assert answer["listings"][0]["lot_number"] == await lot_number(db, live)
    # The sample buyers are rated back, which counts on no profile: a profile counts only the
    # ratings received as a seller (founder, 2026-12-21; REQ-9 AC2, BUG-248).
    priya = await profile(client, people["priya@example.com"])
    assert priya["rating_count"] == 0


async def test_a_new_account_has_no_ratings_yet(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await add_user(db, "Priya Raman")

    assert await profile(client, priya) == {
        "account_id": priya.id,
        "display_name": "Priya Raman",
        "average_stars": None,
        "rating_count": 0,
        "comments": [],
        "listings": [],
    }


async def test_the_average_counts_every_rating_and_the_latest_20_comments_show(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    buyer = await add_user(db, "Priya Raman")
    # 25 ratings, a day apart and oldest first. Every eighth has no comment: 22 have one.
    stars = [5, 4, 3, 5, 5] * 5
    for day in range(25):
        comment = None if day % 8 == 7 else f"Comment {day}"
        await rate(db, buyer, theo, stars[day], comment, START + timedelta(days=day))

    answer = await profile(client, theo)

    assert answer["rating_count"] == 25
    assert answer["average_stars"] == pytest.approx(sum(stars) / 25)
    with_comments = [day for day in range(25) if day % 8 != 7]
    assert len(with_comments) == 22
    latest = with_comments[::-1][:20]
    assert answer["comments"] == [
        {
            "stars": stars[day],
            "comment": f"Comment {day}",
            "month": (START + timedelta(days=day)).strftime("%Y-%m"),
        }
        for day in latest
    ]


async def test_only_unpaid_orders_the_person_bought_are_counted(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await add_user(db, "Priya Raman")
    theo = await add_user(db, "Theo Lindqvist")
    await sale(db, theo, priya, "unpaid")
    await sale(db, theo, priya, "awaiting_payment")
    await sale(db, theo, priya, "paid")
    # Theo sold it, so it is not his to pay.
    await sale(db, priya, theo, "awaiting_payment")

    admin = await add_user(db, "Dana Whitfield")
    admin.is_admin = True
    await db.commit()
    as_admin = await sign_in(db, admin)

    assert (await profile(client, priya, as_admin))["unpaid_order_count"] == 1
    assert (await profile(client, theo, as_admin))["unpaid_order_count"] == 0


@pytest.mark.parametrize(
    "viewer", ["visitor", "member", "the account itself", "suspended admin"]
)
async def test_only_an_admin_who_is_not_suspended_gets_the_unpaid_count(
    client: AsyncClient, db: AsyncSession, viewer: str
) -> None:
    """REQ-8 AC4 (BUG-112): a count that rises 48 hours after a close names that lot's winner."""
    priya = await add_user(db, "Priya Raman")
    theo = await add_user(db, "Theo Lindqvist")
    await sale(db, theo, priya, "unpaid")
    headers = None
    if viewer == "member":
        headers = await sign_in(db, theo)
    elif viewer == "the account itself":
        headers = await sign_in(db, priya)
    elif viewer == "suspended admin":
        admin = await add_user(db, "Dana Whitfield")
        admin.is_admin = True
        admin.suspended_at = START
        await db.commit()
        headers = await sign_in(db, admin)

    response = await client.get(f"/api/profiles/{priya.id}", headers=headers)

    assert response.status_code == 200, response.text
    # Left out, not sent as zero.
    assert "unpaid_order_count" not in response.json()
    assert "unpaid" not in response.text


async def test_an_admin_sees_a_new_account_left_no_orders_unpaid(
    client: AsyncClient, db: AsyncSession
) -> None:
    priya = await add_user(db, "Priya Raman")
    admin = await add_user(db, "Dana Whitfield")
    admin.is_admin = True
    await db.commit()

    answer = await profile(client, priya, await sign_in(db, admin))

    assert answer["unpaid_order_count"] == 0


async def test_a_removed_rating_is_not_shown_counted_or_averaged(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    admin = await add_user(db, "Dana Whitfield")
    await rate(db, priya, theo, 5, "Packed beautifully.", START)
    await rate(db, priya, theo, 1, "Abusive words.", START, removed_by=admin)

    answer = await profile(client, theo)

    assert answer["rating_count"] == 1
    assert answer["average_stars"] == 5
    assert [each["comment"] for each in answer["comments"]] == ["Packed beautifully."]


async def test_a_comment_names_no_writer_even_a_deleted_one(
    client: AsyncClient, db: AsyncSession
) -> None:
    """REQ-9 AC2 (BUG-110): a comment's writer could be told apart as a lot's winner."""
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    gone = await add_user(db, "Gone Person")
    await rate(db, priya, theo, 5, "Packed beautifully.", START + timedelta(days=40))
    await rate(db, gone, theo, 4, "Slow to reply, but the lens was perfect.", START)
    gone.email = None
    gone.display_name = None
    gone.password_hash = None
    gone.deleted_at = START
    await db.commit()

    response = await client.get(f"/api/profiles/{theo.id}")
    answer = response.json()

    assert answer["comments"] == [
        {"stars": 5, "comment": "Packed beautifully.", "month": "2026-11"},
        {
            "stars": 4,
            "comment": "Slow to reply, but the lens was perfect.",
            "month": "2026-10",
        },
    ]
    text = response.text
    for told in ("Priya Raman", "Gone Person", "Deleted user", "writer", "rater"):
        assert told not in text


async def test_drafts_and_bids_are_left_out_and_there_is_no_email(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    # Priya's draft, and her bid on Theo's live lot.
    db.add(Listing(seller_id=priya.id, title="Half-written draft"))
    await db.commit()
    now = await db.scalar(select(func.now()))
    assert now
    live = await publish(db, theo, "live", 45_00, 0, now - timedelta(hours=1))
    await bidding.place(db, live.id, priya.id, 300_00, uuid4())
    await db.commit()
    sold = await publish(db, priya, "sold", 780_00, 9, START + timedelta(days=2))
    await publish(db, priya, "cancelled", 60_00, 0, START + timedelta(days=1))
    cancelled_number = await lot_number(db, sold) + 1

    response = await client.get(f"/api/profiles/{priya.id}")

    assert response.status_code == 200, response.text
    # The whole answer, with no place for a draft, a bid, a maximum or an email.
    assert response.json() == {
        "account_id": priya.id,
        "display_name": "Priya Raman",
        "average_stars": None,
        "rating_count": 0,
        "comments": [],
        "listings": [
            {
                "lot_number": await lot_number(db, sold),
                "title": f"Lot {await lot_number(db, sold)}",
                "photo": copies(await lot_number(db, sold)),
                "status": "sold",
                "price_cents": 780_00,
                "bid_count": 9,
                "ends_at": "2026-10-06T12:00:00Z",
            },
            {
                "lot_number": cancelled_number,
                "title": f"Lot {cancelled_number}",
                "photo": copies(cancelled_number),
                "status": "cancelled",
                "price_cents": 60_00,
                "bid_count": 0,
                "ends_at": "2026-10-05T12:00:00Z",
            },
        ],
    }
    assert "@" not in response.text
    assert "300" not in response.text
    assert "Half-written draft" not in response.text


@pytest.mark.parametrize("account", ["unknown", "deleted"])
async def test_an_unknown_or_deleted_account_is_not_found(
    client: AsyncClient, db: AsyncSession, account: str
) -> None:
    user = await add_user(db, "Gone Person")
    account_id = user.id
    if account == "unknown":
        account_id = user.id + 1
    else:
        user.email = None
        user.display_name = None
        user.deleted_at = func.now()
        await db.commit()

    response = await client.get(f"/api/profiles/{account_id}")

    assert response.status_code == 404
    assert response.json() == {
        "code": "account_not_found",
        "message": "There's no such account.",
    }


# STR-64: a profile's listings follow live, 24 a page (REQ-21 AC1, REQ-15 AC1).


async def listed(db: AsyncSession, seller: User, count: int) -> list[int]:
    """`count` live listings by `seller`, an hour apart: their lot numbers, newest first."""
    numbers = []
    for hour in range(count):
        auction = await publish(
            db, seller, "live", 100_00 + hour, hour, START + timedelta(hours=hour)
        )
        numbers.append(await lot_number(db, auction))
    return numbers[::-1]


async def test_30_listings_come_24_on_the_first_page_and_6_on_the_next(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    newest_first = await listed(db, theo, 30)

    first = (await client.get(f"/api/profiles/{theo.id}", params={"page": 1})).json()
    second = (await client.get(f"/api/profiles/{theo.id}", params={"page": 2})).json()

    assert [each["lot_number"] for each in first["listings"]] == newest_first[:24]
    assert (first["page"], first["pages"], first["total"]) == (1, 2, 30)
    assert [each["lot_number"] for each in second["listings"]] == newest_first[24:]
    assert (second["page"], second["pages"], second["total"]) == (2, 2, 30)
    # The rest of the profile is the same on every page.
    assert first["display_name"] == second["display_name"] == "Theo Lindqvist"


async def test_a_page_past_the_last_is_empty_with_the_right_total(
    client: AsyncClient, db: AsyncSession
) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    await listed(db, theo, 3)

    answer = (await client.get(f"/api/profiles/{theo.id}", params={"page": 5})).json()

    assert answer["listings"] == []
    assert (answer["page"], answer["pages"], answer["total"]) == (5, 1, 3)


async def test_without_page_every_listing_comes_as_before(
    client: AsyncClient, db: AsyncSession
) -> None:
    """For one release, so a front end rolled back by one release keeps working (REQ-21 AC3)."""
    theo = await add_user(db, "Theo Lindqvist")
    newest_first = await listed(db, theo, 30)

    answer = await profile(client, theo)

    assert [each["lot_number"] for each in answer["listings"]] == newest_first
    for paging in ("page", "pages", "total"):
        assert paging not in answer


async def test_each_listing_has_its_end(client: AsyncClient, db: AsyncSession) -> None:
    theo = await add_user(db, "Theo Lindqvist")
    auction = await publish(db, theo, "live", published_at=START)

    for params in ({}, {"page": 1}):
        response = await client.get(f"/api/profiles/{theo.id}", params=params)
        (listing,) = response.json()["listings"]
        assert datetime.fromisoformat(listing["ends_at"]) == auction.ends_at


async def test_a_page_holds_no_draft_and_nothing_kept_from_everyone(
    client: AsyncClient, db: AsyncSession
) -> None:
    """The privacy table: no email, no unpaid count, no rating's writer, no bid or maximum."""
    theo = await add_user(db, "Theo Lindqvist")
    priya = await add_user(db, "Priya Raman")
    db.add(Listing(seller_id=theo.id, title="Half-written draft"))
    await db.commit()
    now = await db.scalar(select(func.now()))
    assert now
    live = await publish(db, theo, "live", 45_00, 0, now - timedelta(hours=1))
    await bidding.place(db, live.id, priya.id, 300_00, uuid4())
    await db.commit()
    await rate(db, priya, theo, 5, "Packed beautifully.", START)
    await sale(db, priya, theo, "unpaid")

    response = await client.get(f"/api/profiles/{theo.id}", params={"page": 1})

    assert response.status_code == 200, response.text
    answer = response.json()
    assert set(answer) == {
        "account_id",
        "display_name",
        "average_stars",
        "rating_count",
        "comments",
        "listings",
        "page",
        "pages",
        "total",
    }
    # The live lot and the one sold to make the rating; the unpaid order is Priya's sale to Theo.
    assert answer["total"] == 2
    assert all(
        set(each)
        == {
            "lot_number",
            "title",
            "photo",
            "status",
            "price_cents",
            "bid_count",
            "ends_at",
        }
        for each in answer["listings"]
    )
    text = response.text
    for kept in ("Half-written draft", "@", "Priya Raman", "maximum", "unpaid"):
        assert kept not in text
