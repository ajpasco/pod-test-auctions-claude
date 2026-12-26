"""STR-78: the shared email layout as the mockup's m-outbid draws it (BUG-20).

The text column is 560 pixels wide at most: `.mail` is 600 wide with 20 pixels of padding on each
side, inside its width. The small words under the button start 20 pixels below it, whether they are
a note or the link that turns the emails off. A mail app has no browser to measure with, so this
reads the inline styles the layout gives each part and adds up what a browser would draw.
"""

import re
from html.parser import HTMLParser

from app.notify.email import Email, Kind, as_html
from app.notify.messages import outbid

ORIGIN = "https://lotline.example"


class _Parts(HTMLParser):
    """Each element's tag and inline style, in order, with the text that follows each start tag."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[dict[str, str]] = []
        self.closed = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        found = dict(attrs)
        self.closed = False
        self.parts.append(
            {
                "tag": tag,
                "style": found.get("style") or "",
                "class": found.get("class") or "",
                "text": "",
            }
        )

    def handle_endtag(self, tag: str) -> None:
        # What follows an end tag is not the text of the element before it.
        self.closed = True

    def handle_data(self, data: str) -> None:
        if self.parts and not self.closed:
            self.parts[-1]["text"] += data


def _parts(html: str) -> list[dict[str, str]]:
    parser = _Parts()
    parser.feed(html)
    return parser.parts


def _style(part: dict[str, str]) -> dict[str, str]:
    pairs = (item.split(":", 1) for item in part["style"].split(";") if ":" in item)
    return {name.strip(): value.strip() for name, value in pairs}


def _px(value: str) -> list[int]:
    """The pixel sizes of a CSS shorthand, in its order. `0` is 0 and `auto` counts as 0."""
    return [
        int(number) if number else 0
        for number in re.findall(r"(\d+)px|\b0\b|auto", value)
    ]


def _sides(value: str) -> tuple[int, int, int, int]:
    """Top, right, bottom and left of a margin or padding shorthand."""
    sizes = _px(value) or [0]
    top, right, bottom, left = {
        1: lambda s: (s[0], s[0], s[0], s[0]),
        2: lambda s: (s[0], s[1], s[0], s[1]),
        3: lambda s: (s[0], s[1], s[2], s[1]),
        4: lambda s: (s[0], s[1], s[2], s[3]),
    }[len(sizes)](sizes)
    return top, right, bottom, left


def _column(parts: list[dict[str, str]]) -> dict[str, str]:
    """The element that holds the heading: the text column."""
    at = next(index for index, part in enumerate(parts) if part["tag"] == "h1")
    return next(_style(part) for part in reversed(parts[:at]) if part["tag"] == "div")


def _text_width(column: dict[str, str]) -> int:
    widest = _px(column["max-width"])[0]
    _, right, _, left = _sides(column.get("padding", "0"))
    # Without border-box, the padding is added outside the maximum (BUG-20).
    return widest - right - left if column.get("box-sizing") == "border-box" else widest


def _gap_under_button(parts: list[dict[str, str]]) -> int:
    """From the button's bottom edge to the top of the first small words under it."""
    button = next(
        index
        for index, part in enumerate(parts)
        if part["tag"] == "a" and "padding:12px 20px" in part["style"]
    )
    small = next(
        index
        for index, part in enumerate(parts)
        if index > button and part["tag"] == "p"
    )
    gap = _sides(_style(parts[small]).get("margin", "0"))[0]
    if not parts[small]["text"].strip():
        # The small words start with the link, whose own padding sits above its words.
        link = parts[small + 1]
        assert link["tag"] == "a"
        gap += _sides(_style(link).get("padding", "0"))[0]
    return gap


def _outbid() -> str:
    email = Email(
        subject="You’ve been outbid on Eames lounge chair and ottoman",
        heading="You’ve been outbid",
        paragraphs=(
            (
                "Eames lounge chair and ottoman is now at $4,825. Your maximum was $4,800. "
                "It ends Dec 19, 7:53 PM EST."
            ),
        ),
        button="Raise bid",
        path="/lots/1291",
    )
    return as_html(email, outbid.KIND, ORIGIN)


def test_the_outbid_email_has_a_560_pixel_text_column() -> None:
    column = _column(_parts(_outbid()))
    assert _text_width(column) == 560
    # Centred, with its padding on both sides as m-outbid's .mail.
    assert column["margin"] == "0 auto"
    assert _sides(column["padding"])[1] == _sides(column["padding"])[3] == 20


def test_the_turn_off_link_is_20_pixels_under_the_button() -> None:
    parts = _parts(_outbid())
    assert "Turn off outbid emails" in [part["text"] for part in parts]
    assert _gap_under_button(parts) == 20


def test_a_note_is_20_pixels_under_the_button_too() -> None:
    email = Email(
        "Reset", "Reset your password", ("Use this link.",), "Open", "/r", note="Once."
    )
    for kind in (Kind(outbid.KIND.write), outbid.KIND):
        assert _gap_under_button(_parts(as_html(email, kind, ORIGIN))) == 20


def test_every_kind_of_email_shares_the_560_pixel_column() -> None:
    email = Email("S", "H", ("P",), "B", "/")
    for kind in (Kind(outbid.KIND.write), outbid.KIND):
        assert _text_width(_column(_parts(as_html(email, kind, ORIGIN)))) == 560
