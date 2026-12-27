"""Stands in for the public fingerprint repository on GitHub: the parts of the contents API the app
calls [42], the commit list, and the page a visitor opens from **Compare with the public copy**.
It keeps every repository in memory, as one branch, and never prints a token.

A token that starts with `refused` is refused, as GitHub refuses a revoked one with 401. Any other
token may write. Reading needs no token: the repository is public."""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import APIRouter, Body, Header, Request, Response
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/github")
# Each repository's files, by path, and its commits, oldest first.
files: dict[str, dict[str, bytes]] = {}
commits: dict[str, list[Commit]] = {}

RAW = "application/vnd.github.raw+json"


@dataclass(frozen=True)
class Commit:
    sha: str
    message: str
    path: str


def _refused(authorization: str | None) -> JSONResponse | None:
    token = (authorization or "").removeprefix("Bearer ").removeprefix("token ")
    if token.startswith("refused"):
        return JSONResponse(
            {"message": "Bad credentials", "status": "401"}, status_code=401
        )
    return None


def _not_found() -> JSONResponse:
    return JSONResponse({"message": "Not Found", "status": "404"}, status_code=404)


def _blob_sha(content: bytes) -> str:
    # The shape of Git's blob ID. Nothing here depends on it being exact.
    return hashlib.sha1(
        b"blob %d\0" % len(content) + content, usedforsecurity=False
    ).hexdigest()


@router.get("/repos/{owner}/{repo}/contents/{path:path}", response_model=None)
async def read_file(
    owner: str,
    repo: str,
    path: str,
    request: Request,
    authorization: Annotated[str | None, Header()] = None,
) -> Response:
    """Answers as GitHub's "get repository content" does: the raw file when asked for the raw
    media type, otherwise JSON with the content in base64."""
    if refused := _refused(authorization):
        return refused
    content = files.get(f"{owner}/{repo}", {}).get(path)
    if content is None:
        return _not_found()
    if RAW in request.headers.get("accept", ""):
        return Response(content, media_type="application/octet-stream")
    return JSONResponse(
        {
            "type": "file",
            "path": path,
            "sha": _blob_sha(content),
            "encoding": "base64",
            "content": base64.b64encode(content).decode(),
        }
    )


@router.put("/repos/{owner}/{repo}/contents/{path:path}", response_model=None)
async def create_file(
    owner: str,
    repo: str,
    path: str,
    body: Annotated[dict[str, Any], Body()],
    authorization: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    """Answers as GitHub's "create or update file contents" does. Without the current file's `sha`,
    an existing file is not replaced: GitHub answers 422."""
    if refused := _refused(authorization):
        return refused
    name = f"{owner}/{repo}"
    kept = files.setdefault(name, {})
    if path in kept and body.get("sha") != _blob_sha(kept[path]):
        return JSONResponse(
            {"message": 'Invalid request.\n\n"sha" wasn\'t supplied.', "status": "422"},
            status_code=422,
        )
    content = base64.b64decode(str(body.get("content", "")))
    kept[path] = content
    commit = Commit(secrets.token_hex(20), str(body.get("message", "")), path)
    commits.setdefault(name, []).append(commit)
    return JSONResponse(
        {
            "content": {"path": path, "sha": _blob_sha(content)},
            "commit": {"sha": commit.sha, "message": commit.message},
        },
        status_code=201,
    )


@router.get("/repos/{owner}/{repo}/commits")
async def list_commits(
    owner: str, repo: str, path: str | None = None
) -> list[dict[str, Any]]:
    """Answers as GitHub's "list commits" does, newest first, optionally only those changing
    `path`."""
    found = commits.get(f"{owner}/{repo}", [])
    return [
        {"sha": commit.sha, "commit": {"message": commit.message}}
        for commit in reversed(found)
        if path is None or path == commit.path
    ]


@router.get("/{owner}/{repo}/blob/{ref}/{path:path}", response_model=None)
async def show_file(owner: str, repo: str, ref: str, path: str) -> Response:
    """The file as a visitor sees it on github.com. Here, the file itself."""
    content = files.get(f"{owner}/{repo}", {}).get(path)
    if content is None:
        return _not_found()
    return Response(content, media_type="application/json")
