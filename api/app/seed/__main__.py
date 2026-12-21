"""Creates the first admin: `python -m app.seed --name "<display name>"`. With `--load-test` it
adds 100,000 listings instead, on a developer's computer only. Safe to run twice."""

import argparse
import asyncio

from app.accounts.errors import NameNotAllowed, NameTaken
from app.accounts.first_admin import make_first_admin
from app.db.engine import make_engine, make_sessions
from app.seed import load_test
from app.settings import get_settings


async def main(name: str) -> None:
    settings = get_settings()
    engine = make_engine(settings.database_url.get_secret_value())
    try:
        async with make_sessions(engine)() as db:
            made = await make_first_admin(db, settings.admin_email, name)
    finally:
        await engine.dispose()
    print(
        "The first admin is ready." if made else "ADMIN_EMAIL already has an account."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="python -m app.seed", description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--name", help="the admin's display name")
    choice.add_argument(
        "--load-test",
        action="store_true",
        help="add 100,000 listings, to check the speed of search",
    )
    arguments = parser.parse_args()
    try:
        if arguments.load_test:
            asyncio.run(load_test.main())
        else:
            asyncio.run(main(arguments.name))
    except NameNotAllowed:
        raise SystemExit("Use 2 to 30 letters, numbers or spaces.") from None
    except NameTaken:
        raise SystemExit("That name is taken. Try another.") from None
