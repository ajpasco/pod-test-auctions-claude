"""Choosing emails decides what is sent, so these tests share the stand-in for Postmark."""

from tests.notify.conftest import postmark, sessions

__all__ = ["postmark", "sessions"]
