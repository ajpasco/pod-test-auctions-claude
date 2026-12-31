"""Sentry and JSON logs. Both hold a user ID and no other personal data (REQ-16 AC9): a log
line holds any text shaped like an email address as "[email]"."""

import json
import logging
import re
import time
import traceback
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import sentry_sdk
from sentry_sdk.integrations.argv import ArgvIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.settings import Settings

if TYPE_CHECKING:
    from sentry_sdk.types import Event, Hint

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_user_id: ContextVar[int | None] = ContextVar("user_id", default=None)

# The text of these libraries' errors can quote the values they were given.
_QUOTES_VALUES = ("sqlalchemy", "psycopg", "pydantic", "fastapi")
_WITHHELD = "message withheld: it can quote private values"
# Text shaped like an email address, which a log line holds as "[email]" (REQ-16 AC9). It starts
# only where a run of address characters starts, so a long run is tried once (BUG-406).
_EMAIL = re.compile(r"(?<![\w.%+-])[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")


def start(settings: Settings) -> None:
    """Starts Sentry and JSON logs. Called once, when a process starts.

    Sentry gets every unhandled error, and every log line at the error level.
    """
    start_logs()
    sentry_sdk.init(
        dsn=settings.sentry_dsn_api,
        environment=settings.app_env,
        release=settings.release_commit,
        # An error log becomes an event. No other log line is sent.
        integrations=[LoggingIntegration(level=None, event_level=logging.ERROR)],
        # It adds the command line, which can hold a name or an email.
        disabled_integrations=[ArgvIntegration],
        before_send=_withhold_values,
        # Only errors are sent, not a count of healthy requests.
        auto_session_tracking=False,
        data_collection={
            "user_info": False,
            "cookies": {"mode": "off"},
            "http_bodies": [],
            "http_headers": {
                "request": {
                    "mode": "allowlist",
                    "terms": ["content-type", "user-agent"],
                }
            },
            "url_query_params": {"mode": "off"},
            "stack_frame_variables": False,
            "database_query_data": False,
            "queues": False,
        },
    )


def set_user(user_id: int) -> None:
    """Names the signed-in user in this request's logs and errors, by ID only."""
    _user_id.set(user_id)
    sentry_sdk.set_user({"id": str(user_id)})


def request_id() -> str:
    """The ID of the request being answered."""
    return _request_id.get() or ""


def _withhold_values(event: Event, _hint: Hint) -> Event:
    for error in event.get("exception", {}).get("values", []):
        if str(error.get("module") or "").startswith(_QUOTES_VALUES):
            error["value"] = _WITHHELD
    return event


class _JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": _request_id.get(),
            "user_id": _user_id.get(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info and record.exc_info[1]:
            entry["error"] = _describe(record.exc_info[1])
        masked = {
            key: _EMAIL.sub("[email]", value) if isinstance(value, str) else value
            for key, value in entry.items()
        }
        return json.dumps(masked, default=str)


def _describe(error: BaseException) -> str:
    """The traceback, without the text of errors that quote values."""
    parts = []
    seen: BaseException | None = error
    while seen:
        quotes = type(seen).__module__.startswith(_QUOTES_VALUES)
        parts += traceback.format_tb(seen.__traceback__)
        parts.append(f"{type(seen).__name__}: {_WITHHELD if quotes else seen}\n")
        seen = seen.__cause__ or (
            None if seen.__suppress_context__ else seen.__context__
        )
    return "".join(parts)


class _Stdout(logging.Handler):
    """Writes to whatever standard output is at the time, so a test can capture it."""

    def emit(self, record: logging.LogRecord) -> None:
        print(self.format(record), flush=True)


def start_logs() -> None:
    """Makes every log line JSON. The API calls it again once its server has started, because
    `fastapi run` sets up logs of its own after the app is loaded."""
    handler = _Stdout()
    handler.setFormatter(_JsonLines())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "fastapi"):
        logging.getLogger(name).handlers.clear()
        logging.getLogger(name).propagate = True
    # At the info level it writes the whole address of each call, with its query.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # Uvicorn's own request line holds the query, so RequestLog writes one without it.
    logging.getLogger("uvicorn.access").disabled = True


class RequestLog:
    """Gives each request an ID, and writes one line about it when it ends."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.log = logging.getLogger("app.requests")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        identity = _given_id(scope) or str(uuid.uuid4())
        _request_id.set(identity)
        _user_id.set(None)
        started = time.monotonic()
        status = 500

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = identity
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            fields = {
                "method": scope["method"],
                "path": scope["path"],
                "status": status,
                "ms": round((time.monotonic() - started) * 1000),
            }
            self.log.info("request", extra={"fields": fields})


def _given_id(scope: Scope) -> str | None:
    """The front end's ID for this request. Only a UUID is believed, as it goes in the logs."""
    for name, value in scope["headers"]:
        if name == b"x-request-id":
            try:
                return str(uuid.UUID(value.decode("latin-1")))
            except ValueError:
                return None
    return None
