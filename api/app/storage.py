"""Cloudflare R2, through its S3-compatible API. The only module that talks to it."""

from pathlib import Path

import boto3
from boto3.exceptions import S3UploadFailedError
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.settings import StorageSettings


class StorageError(Exception):
    """R2 refused or did not answer."""


def store_file(settings: StorageSettings, key: str, path: Path) -> None:
    """Writes a file to the private bucket and returns once it is there. It blocks."""
    r2 = boto3.client(
        "s3",
        endpoint_url=settings.r2_endpoint,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key.get_secret_value(),
        region_name="auto",
        config=Config(
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
        ),
    )
    try:
        r2.upload_file(str(path), settings.r2_bucket, key)
    except (S3UploadFailedError, BotoCoreError, ClientError) as error:
        raise StorageError(f"could not store {key}") from error
