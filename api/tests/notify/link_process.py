"""Sends emails with Sentry on, in a process of its own, as the worker does:
`python -m tests.notify.link_process <token> <notification ID>...`. Every link it makes has the
token it is given, so the test knows what to look for. Prints each job's task, arguments and
status."""

import asyncio
import json
import secrets
import sys

from app import observability
from app.db.engine import make_engine, make_sessions
from app.jobs import Job
from app.notify.messages import KINDS
from app.settings import get_settings
from tests.notify.kinds import TEST_KINDS
from tests.support.tasks import run_tasks


async def main(token: str, notification_ids: list[int]) -> None:
    settings = get_settings()
    observability.start(settings)
    KINDS.update(TEST_KINDS)
    secrets.token_urlsafe = lambda _bytes=None: token
    engine = make_engine(settings.database_url.get_secret_value())
    done = await run_tasks(
        make_sessions(engine),
        *(Job("send_notification", {"notification_id": i}) for i in notification_ids),
    )
    await engine.dispose()
    print(json.dumps({"jobs": done}))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], [int(value) for value in sys.argv[2:]]))
