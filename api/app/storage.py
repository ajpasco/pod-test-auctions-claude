"""Cloudflare R2, through its S3-compatible API. The only module that talks to it. Every call
blocks, so run it in a thread."""

import shutil
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Any

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.settings import Settings, StorageSettings


class StorageError(Exception):
    """R2 refused or did not answer."""


class FileMissing(StorageError):
    """There is no file of that name."""


def _connect(settings: StorageSettings) -> Any:
    # A session of its own, because threads cannot share boto3's default one.
    return boto3.session.Session().client(
        "s3",
        endpoint_url=settings.r2_endpoint,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key.get_secret_value(),
        region_name="auto",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
        ),
    )


@contextmanager
def _failing_as(message: str) -> Iterator[None]:
    """Turns the library's errors into this module's."""
    try:
        yield
    except ClientError as error:
        missing = error.response.get("Error", {}).get("Code") == "NoSuchKey"
        raise (FileMissing if missing else StorageError)(message) from error
    except (S3UploadFailedError, BotoCoreError) as error:
        raise StorageError(message) from error


def store_file(settings: StorageSettings, key: str, path: Path) -> None:
    """Writes a file to the private bucket and returns once it is there."""
    with _failing_as(f"could not store {key}"):
        _connect(settings).upload_file(str(path), settings.r2_bucket, key)


def fetch_file(settings: StorageSettings, key: str, path: Path) -> None:
    """Copies a file of the private bucket to `path`. Raises FileMissing."""
    with _failing_as(f"could not read {key}"):
        answer = _connect(settings).get_object(Bucket=settings.r2_bucket, Key=key)
        with path.open("wb") as file:
            shutil.copyfileobj(answer["Body"], file)


def upload_address(
    settings: StorageSettings, key: str, content_type: str, lasts: timedelta
) -> str:
    """An address that takes one file of one type into the private bucket, with PUT."""
    address: str = _connect(settings).generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.r2_bucket,
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=int(lasts.total_seconds()),
    )
    return address


def read_upload(settings: StorageSettings, key: str, most: int) -> bytes:
    """Up to `most` bytes of a file in the private bucket. Raises FileMissing."""
    with _failing_as(f"could not read {key}"):
        answer = _connect(settings).get_object(Bucket=settings.r2_bucket, Key=key)
        with answer["Body"] as body:
            data: bytes = body.read(most)
    return data


def delete_upload(settings: StorageSettings, key: str) -> None:
    """Deletes a file from the private bucket, if it is there: an upload or an old backup."""
    with _failing_as(f"could not delete {key}"):
        _connect(settings).delete_object(Bucket=settings.r2_bucket, Key=key)


def store_copy(settings: Settings, key: str, data: bytes) -> None:
    """Writes a photo's WebP copy to the public bucket, where anyone with its address sees it."""
    with _failing_as(f"could not store {key}"):
        _put_copy(_connect(settings), settings, key, data)


def store_missing_copies(settings: Settings, files: Mapping[str, Path]) -> None:
    """Writes the WebP copies the public bucket lacks. One client does it all, because making one
    takes far longer than a call."""
    client = _connect(settings)
    for key, path in files.items():
        try:
            with _failing_as(f"could not read {key}"):
                found = client.get_object(Bucket=settings.r2_public_bucket, Key=key)
                found["Body"].read()
        except FileMissing:
            with _failing_as(f"could not store {key}"):
                _put_copy(client, settings, key, path.read_bytes())


def _put_copy(client: Any, settings: Settings, key: str, data: bytes) -> None:
    client.put_object(
        Bucket=settings.r2_public_bucket, Key=key, Body=data, ContentType="image/webp"
    )


def delete_copy(settings: Settings, key: str) -> None:
    """Deletes a file from the public bucket, if it is there."""
    with _failing_as(f"could not delete {key}"):
        _connect(settings).delete_object(Bucket=settings.r2_public_bucket, Key=key)
