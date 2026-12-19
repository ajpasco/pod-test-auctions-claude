"""Makes this worktree's database: `python -m local.database create` or `reset`."""

import sys

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.settings import DatabaseSettings, load


def main(action: str) -> None:
    settings = load(DatabaseSettings)
    settings.refuse_outside_local("This command")
    address = settings.database_url.get_secret_value()
    name = sql.Identifier(str(conninfo_to_dict(address)["dbname"]))
    with psycopg.connect(
        make_conninfo(address, dbname="postgres"), autocommit=True
    ) as server:
        if action == "reset":
            server.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(name)
            )
        try:
            server.execute(sql.SQL("CREATE DATABASE {}").format(name))
        except psycopg.errors.DuplicateDatabase:
            pass


if __name__ == "__main__":
    if sys.argv[1:] not in (["create"], ["reset"]):
        raise SystemExit("usage: python -m local.database create|reset")
    main(sys.argv[1])
