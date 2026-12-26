"""What an email says, and the layout they all share (docs/mockup.html, Emails)."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from html import escape

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Notification


@dataclass(frozen=True)
class Email:
    """Plain text in every part. The layout escapes it."""

    subject: str
    heading: str
    paragraphs: tuple[str, ...]
    button: str
    # The front end's page the button opens. It can hold a link's token, so it is never printed.
    path: str = field(repr=False)
    # The small print under the button.
    note: str = ""


@dataclass(frozen=True)
class Kind:
    """A kind of email. `write` reads what it is about, from the notification's subject."""

    write: Callable[[AsyncSession, Notification], Awaitable[Email]]
    # The words of the link to Settings, such as "Turn off outbid emails". Only a kind that has
    # them can be turned off.
    turn_off: str | None = None


def as_text(email: Email, kind: Kind, origin: str) -> str:
    parts = [
        email.heading,
        *email.paragraphs,
        f"{email.button}: {origin}{email.path}",
        email.note,
        f"{kind.turn_off}: {origin}/settings" if kind.turn_off else "",
    ]
    return "\n\n".join(filter(None, parts))


# An email cannot load the app's styles, so these repeat web/styles/tokens.css. Each element has its
# own, as some mail apps drop the <style> block, which only adds the dark colours.
_FONT = "font-family:Geist,system-ui,-apple-system,'Segoe UI',sans-serif"
_DARK = """
@media (prefers-color-scheme: dark) {
  .page { background: #121214 !important; color: #f4f4f5 !important; }
  .small { color: #a9a9b0 !important; }
}
"""


def as_html(email: Email, kind: Kind, origin: str) -> str:
    paragraphs = "".join(
        f'<p style="margin:0 0 12px">{escape(text)}</p>' for text in email.paragraphs
    )
    small = escape(email.note)
    # The small words start 20 pixels under the button, as m-outbid draws it. A link that comes
    # first has 12 pixels of its own above its words, for its 44-pixel touch target (BUG-20).
    gap = 20 if small or not kind.turn_off else 8
    if kind.turn_off:
        small += (
            f'{"<br>" if small else ""}<a href="{escape(origin)}/settings"'
            ' style="display:inline-block;padding:12px 0;color:inherit">'
            f"{escape(kind.turn_off)}</a>"
        )
    if small:
        small = f'<p class="small" style="margin:{gap}px 0 0;color:#69696e">{small}</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<meta name="color-scheme" content="light dark">
<title>{escape(email.subject)}</title>
<style>{_DARK}</style>
</head>
<body class="page" style="margin:0;background:#ffffff;color:#171719">
<div style="box-sizing:border-box;max-width:600px;margin:0 auto;padding:24px 20px;font-size:14px;\
line-height:1.5;overflow-wrap:anywhere;{_FONT}">
<h1 style="margin:0 0 12px;font-size:32px;line-height:1.2">{escape(email.heading)}</h1>
{paragraphs}
<a href="{escape(origin + email.path)}" style="display:inline-block;padding:12px 20px;\
border-radius:999px;background:#f44223;color:#171719;font-weight:600;text-decoration:none">\
{escape(email.button)}</a>
{small}
</div>
</body>
</html>
"""
