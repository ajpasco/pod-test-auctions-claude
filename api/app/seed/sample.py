"""Loads the sample data: `bin/sample-data`. Each feature has a file beside this one whose
`load` adds its rows and changes nothing the second time."""

import asyncio

from app.db.engine import make_engine, make_sessions
from app.seed import accounts, admin, bids, closed, listings, orders, ratings
from app.settings import get_settings

# In this order, because later files use the rows of earlier ones. The closed sale's bids go in
# before the live lots' later ones, because the limit on each account's bids counts every bid
# after a bid's time.
FILES = (accounts, listings, closed, bids, orders, ratings, admin)


async def main() -> None:
    settings = get_settings()
    settings.refuse_outside_local("The sample data")
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            for file in FILES:
                await file.load(db)
            await db.commit()
    finally:
        await engine.dispose()
    print("The sample data is loaded.")


if __name__ == "__main__":
    asyncio.run(main())
