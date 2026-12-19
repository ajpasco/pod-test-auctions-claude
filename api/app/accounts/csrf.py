"""The token that shows a change came from the app's own page (OWASP's signed double submit)."""

import hashlib
import hmac

from app.settings import get_settings


def token_for(session_token: str) -> str:
    """The CSRF token of a session. It is worked out from the session's token, not stored."""
    secret = get_settings().csrf_secret.get_secret_value()
    return hmac.new(secret.encode(), session_token.encode(), hashlib.sha256).hexdigest()


def matches(session_token: str, given: str | None) -> bool:
    return hmac.compare_digest(
        token_for(session_token).encode(), (given or "").encode()
    )
