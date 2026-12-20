"""Stands in for Cloudflare R2: keeps each file in a folder of the computer's temporary files. It
takes any signature, and answers a browser on any page as the bucket's CORS policy does."""

import asyncio
import hashlib
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Request, Response

router = APIRouter()

# Kept between runs of `bin/dev`, whose database still names the files. Each worktree has its own.
FOLDER = Path(tempfile.gettempdir(), f"lotline-storage-{os.environ.get('LOCAL_PORT')}")

ANY_PAGE = {"Access-Control-Allow-Origin": "*"}


def file_of(bucket: str, key: str) -> Path:
    """Named by a hash, so no key can lead out of the folder."""
    FOLDER.mkdir(exist_ok=True)
    return FOLDER / hashlib.sha256(f"{bucket}/{key}".encode()).hexdigest()


def answer(path: Path, media_type: str | None = None) -> Response:
    if not path.exists():
        error = "<Error><Code>NoSuchKey</Code><Message>No such file.</Message></Error>"
        return Response(error, 404, media_type="application/xml")
    return Response(path.read_bytes(), media_type=media_type)


@router.options("/r2/{bucket}/{key:path}")
def allow(bucket: str, key: str) -> Response:
    allowed = {
        "Access-Control-Allow-Methods": "PUT",
        "Access-Control-Allow-Headers": "Content-Type",
    }
    return Response(headers=ANY_PAGE | allowed)


@router.put("/r2/{bucket}/{key:path}")
async def put(bucket: str, key: str, request: Request) -> Response:
    body = await request.body()
    await asyncio.to_thread(file_of(bucket, key).write_bytes, body)
    return Response(headers=ANY_PAGE)


@router.get("/r2/{bucket}/{key:path}")
def get(bucket: str, key: str) -> Response:
    return answer(file_of(bucket, key))


@router.delete("/r2/{bucket}/{key:path}")
def delete(bucket: str, key: str) -> Response:
    file_of(bucket, key).unlink(missing_ok=True)
    return Response(status_code=204)


@router.get("/photos/{key:path}")
def show(key: str) -> Response:
    """The public bucket's own address, `R2_PUBLIC_BASE_URL`."""
    bucket = os.environ["R2_PUBLIC_BUCKET"]
    return answer(file_of(bucket, key), "image/webp")
