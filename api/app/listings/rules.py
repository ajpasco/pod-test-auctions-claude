"""What a listing needs before anyone else can see it (REQ-2 AC1). `schemas/listings.py` has each
field's limits, and refuses a wrong value before it is saved."""

import re
from collections.abc import Collection
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Listing
from app.schemas.listings import CITY_AND_STATE

LATEST_START = timedelta(days=7)

# The PRD's messages, in the order of the form.
MESSAGES = {
    "title": "Enter a title of up to 80 characters.",
    "description": "Enter a description of up to 2,000 characters.",
    "category": "Choose a category.",
    "location": "Enter the item's city and state.",
    "starting_price_cents": "Enter a price from $1 to $10,000.",
    "length_days": "Choose a length.",
    "starts_at": "Choose a time within the next 7 days.",
}


def unstorable(values: dict[str, object]) -> dict[str, str]:
    """The message for each value the database could not hold or give back."""
    return {
        name: MESSAGES[name]
        for name, value in values.items()
        # PostgreSQL text has no zero byte, and Python has no year before 1 or after 9999.
        if (isinstance(value, str) and "\0" in value)
        or (isinstance(value, datetime) and not 2000 <= value.year < 3000)
    }


async def problems(
    db: AsyncSession, listing: Listing, photo_states: Collection[str]
) -> dict[str, str]:
    """The message for each field that is empty or no longer right. An empty start means now.
    `photo_states` is each state its photos are in."""
    found: dict[str, str] = {}
    if photo_problem := _photo_problem(photo_states):
        found["photos"] = photo_problem
    for name, message in MESSAGES.items():
        if name != "starts_at" and getattr(listing, name) is None:
            found[name] = message
    # A draft saved before a location had to be a city and state still needs one (BUG-390).
    if listing.location is not None and not re.fullmatch(
        CITY_AND_STATE, listing.location
    ):
        found["location"] = MESSAGES["location"]
    if listing.starts_at is not None:
        now = (await db.execute(select(func.clock_timestamp()))).scalar_one()
        if not now < listing.starts_at <= now + LATEST_START:
            found["starts_at"] = MESSAGES["starts_at"]
    return found


def _photo_problem(states: Collection[str]) -> str | None:
    if not states:
        return "Add 1 to 8 photos."
    if "refused" in states:
        return "Use JPEG, PNG or HEIC files up to 10 MB."
    if "checking" in states:
        return "Wait until every photo is added."
    return None
