"""Copies of finished bid logs outside the app, on GitHub (REQ-10 AC7). Each closed auction's file
is committed once, through GitHub's contents API [42], and never replaced. The closer queues the
task once the close commits, and the minute sweep starts it for any closed auction still without a
copy."""

import base64
import json
import logging
from dataclasses import replace
from typing import Any, Self

import httpx
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Auction, PublishedFingerprint
from app.jobs import Job
from app.log import public_log
from app.log.errors import CopyNotPublished, LogNotFound, TokenRefused
from app.settings import Settings, get_settings

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30
# The statuses with a result to publish. A cancelled auction has none.
CLOSED = ("sold", "unsold")

_JSON = "application/vnd.github+json"
_RAW = "application/vnd.github.raw+json"
_SAVED = TypeAdapter(public_log.SavedLog)


def job(auction_id: int) -> Job:
    return Job("publish_log", {"auction_id": auction_id})


async def publish(db: AsyncSession, auction_id: int, *, first_try: bool = True) -> None:
    """Commits one closed auction's log to the public repository, unless its copy is recorded.
    A file already there is never replaced: when it is this log, it is recorded; when it is not,
    the team is told once and the file is recorded as it stands, so the page links to what anyone
    can read. Raises CopyNotPublished when GitHub may answer later, and TokenRefused when it
    refuses the token, which tells the team on the first try, so once for each task and not on
    each of its retries."""
    if await db.get(PublishedFingerprint, auction_id) is not None:
        return
    status = await db.scalar(select(Auction.status).where(Auction.id == auction_id))
    if status not in CLOSED:
        return
    try:
        saved = await public_log.read_whole(db, auction_id)
    except LogNotFound:
        return
    # Nothing is held open while GitHub answers.
    await db.commit()

    settings = get_settings()
    path = public_log.copy_path(saved.lot)
    file = _written(
        replace(saved, public_copy_url=public_log.copy_url(settings, saved.lot))
    )
    final = saved.entries[-1].hash
    try:
        async with _GitHub(settings) as github:
            found, commit = await _put(
                github, path, file, f"Lot {saved.lot}: final fingerprint {final}"
            )
    except TokenRefused:
        if first_try:
            log.error("GitHub refused the fingerprint repository's token")
        raise
    if found is None or _same(found, file):
        await _record(db, auction_id, final, commit)
        return
    fields = {"auction_id": auction_id, "lot": saved.lot, "commit": commit}
    log.error(
        "the public repository already holds a different file for this lot, and it was left alone",
        extra={"fields": fields},
    )
    await _record(db, auction_id, _final(found), commit)


async def _put(
    github: _GitHub, path: str, file: bytes, message: str
) -> tuple[bytes | None, str]:
    """Commits the file unless one is there. Returns the file already there, or None when this
    commit made it, and the commit that wrote it."""
    found = await _read(github, path)
    if found is None:
        commit = await _create(github, path, file, message)
        if commit is not None:
            return None, commit
        # Another run committed it a moment ago.
        found = await _read(github, path)
        if found is None:
            raise CopyNotPublished("GitHub refused the file and has none")
    return found, await _commit_of(github, path)


def _written(saved: public_log.SavedLog) -> bytes:
    """The file as the browser's **Save log** writes it."""
    data = _SAVED.dump_python(saved, mode="json")
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()


def _parsed(file: bytes) -> dict[str, Any] | None:
    try:
        data = json.loads(file)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _same(found: bytes, file: bytes) -> bool:
    """The same log and result. Only the time each copy was saved may differ."""
    theirs, ours = _parsed(found), _parsed(file)
    if theirs is None or ours is None:
        return False
    return {**theirs, "saved_at": None} == {**ours, "saved_at": None}


def _final(found: bytes) -> str:
    """The final fingerprint the file gives, or nothing when it gives none."""
    entries = (_parsed(found) or {}).get("entries")
    last = entries[-1] if isinstance(entries, list) and entries else None
    value = last.get("hash") if isinstance(last, dict) else None
    return value if isinstance(value, str) else ""


async def _record(
    db: AsyncSession, auction_id: int, fingerprint: str, commit: str
) -> None:
    await db.execute(
        insert(PublishedFingerprint)
        .values(auction_id=auction_id, fingerprint=fingerprint, commit_sha=commit)
        .on_conflict_do_nothing()
    )
    await db.commit()


class _GitHub:
    """GitHub's REST API for the fingerprint repository. No message it raises holds the token."""

    def __init__(self, settings: Settings) -> None:
        api = "https://api.github.com"
        if settings.local_services_url:
            api = f"{settings.local_services_url}/github"
        self.repo = f"/repos/{settings.fingerprint_repo}"
        self.client = httpx.AsyncClient(
            base_url=api,
            timeout=TIMEOUT_SECONDS,
            headers={
                "Authorization": f"Bearer {settings.fingerprint_repo_token.get_secret_value()}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.client.aclose()

    async def call(self, method: str, path: str, **options: Any) -> httpx.Response:
        try:
            answer = await self.client.request(method, f"{self.repo}{path}", **options)
        except httpx.HTTPError as error:
            raise CopyNotPublished(
                f"GitHub did not answer: {type(error).__name__}"
            ) from None
        if answer.status_code in (401, 403):
            raise TokenRefused(f"GitHub refused the token with {answer.status_code}")
        if answer.status_code == 429 or answer.is_server_error:
            raise CopyNotPublished(f"GitHub answered {answer.status_code}")
        return answer


async def _read(github: _GitHub, path: str) -> bytes | None:
    """The file in the repository, or None when there is none."""
    answer = await github.call("GET", f"/contents/{path}", headers={"Accept": _RAW})
    if answer.status_code == 404:
        return None
    _expect(answer, 200)
    return answer.content


async def _create(github: _GitHub, path: str, file: bytes, message: str) -> str | None:
    """Commits a new file and returns the commit's ID, or None when a file is already there."""
    answer = await github.call(
        "PUT",
        f"/contents/{path}",
        headers={"Accept": _JSON},
        json={"message": message, "content": base64.b64encode(file).decode()},
    )
    if answer.status_code in (409, 422):
        return None
    if answer.status_code == 404:
        # GitHub's answer when the token cannot see the repository.
        raise TokenRefused("GitHub cannot find the repository with this token")
    _expect(answer, 201)
    sha = answer.json().get("commit", {}).get("sha")
    if not isinstance(sha, str):
        raise CopyNotPublished("GitHub's answer has no commit")
    return sha


async def _commit_of(github: _GitHub, path: str) -> str:
    """The newest commit that wrote the file. It is the only one, since nothing replaces a file."""
    answer = await github.call(
        "GET",
        "/commits",
        params={"path": path, "per_page": 1},
        headers={"Accept": _JSON},
    )
    _expect(answer, 200)
    found = answer.json()
    sha = found[0].get("sha") if isinstance(found, list) and found else None
    if not isinstance(sha, str):
        raise CopyNotPublished("GitHub lists no commit for the file yet")
    return sha


def _expect(answer: httpx.Response, status: int) -> None:
    if answer.status_code != status:
        raise CopyNotPublished(f"GitHub answered {answer.status_code}")
