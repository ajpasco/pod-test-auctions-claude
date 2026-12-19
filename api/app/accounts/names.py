"""The rule for display names (REQ-1 AC2)."""

import re

from app.accounts.errors import NameNotAllowed


def check_display_name(name: str) -> str:
    """Returns the name, or raises NameNotAllowed. Letters of any alphabet are allowed."""
    if (
        not 2 <= len(name) <= 30
        or name != name.strip()
        or not re.fullmatch(r"[^\W_]+( [^\W_]+)*", name)
    ):
        raise NameNotAllowed
    return name
