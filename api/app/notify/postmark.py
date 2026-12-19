"""Calls Postmark: https://postmarkapp.com/developer/api/email-api."""

import httpx

from app.notify.errors import NotSent, OutcomeUnknown
from app.settings import Settings

TIMEOUT_SECONDS = 30
# The code of Postmark's answer during its own maintenance.
_MAINTENANCE = 100


async def deliver(
    settings: Settings,
    *,
    notification_id: int,
    to: str,
    subject: str,
    html: str,
    text: str,
) -> None:
    """Returns once Postmark has taken the message. Its errors can quote the recipient, so only
    their codes are repeated."""
    api = "https://api.postmarkapp.com"
    if settings.local_services_url:
        api = f"{settings.local_services_url}/postmark"
    message = {
        "From": f"Lotline <{settings.mail_from}>",
        "To": to,
        "Subject": subject,
        "HtmlBody": html,
        "TextBody": text,
        # Postmark would otherwise be able to replace the links and see each one opened.
        "TrackLinks": "None",
        "TrackOpens": False,
        # Finds the message in Postmark when the app never learned what became of it.
        "Metadata": {"notification_id": str(notification_id)},
    }
    token = settings.postmark_api_token.get_secret_value()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            answer = await client.post(
                f"{api}/email",
                json=message,
                headers={
                    "Accept": "application/json",
                    "X-Postmark-Server-Token": token,
                },
            )
    except (httpx.ConnectError, httpx.ConnectTimeout) as error:
        raise NotSent("Postmark could not be reached") from error
    except httpx.HTTPError as error:
        raise OutcomeUnknown(type(error).__name__) from error

    code = _error_code(answer)
    outcome = f"Postmark answered {answer.status_code} with error code {code}"
    if answer.is_client_error or code == _MAINTENANCE:
        raise NotSent(outcome)
    if not answer.is_success:
        raise OutcomeUnknown(outcome)


def _error_code(answer: httpx.Response) -> int | None:
    try:
        body = answer.json()
    except ValueError:
        return None
    code = body.get("ErrorCode") if isinstance(body, dict) else None
    return code if isinstance(code, int) else None
