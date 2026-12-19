"""Stands in for Postmark: keeps each message and sends none. `bin/sent-mail` prints them."""

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Body

from app.settings import DatabaseSettings, load

router = APIRouter()
sent: list[dict[str, Any]] = []


@router.post("/postmark/email")
async def send(message: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    """Answers as https://postmarkapp.com/developer/api/email-api does."""
    sent.append(message)
    return {
        "To": message.get("To"),
        "SubmittedAt": datetime.now(UTC).isoformat(),
        "MessageID": str(uuid.uuid4()),
        "ErrorCode": 0,
        "Message": "OK",
    }


@router.get("/sent-mail")
async def read_sent() -> list[dict[str, Any]]:
    return sent


def main() -> None:
    settings = load(DatabaseSettings)
    settings.refuse_outside_local("This command")
    try:
        messages = httpx.get(f"{settings.local_services_url}/sent-mail").json()
    except httpx.TransportError:
        raise SystemExit("Nothing is running. Start bin/dev first.") from None
    if not messages:
        print("No messages have been sent.")
    for message in messages:
        for name in ("From", "To", "Subject"):
            print(f"{name}: {message.get(name, '')}")
        print(
            f"\n{message.get('TextBody') or message.get('HtmlBody') or ''}\n{'-' * 72}"
        )


if __name__ == "__main__":
    main()
