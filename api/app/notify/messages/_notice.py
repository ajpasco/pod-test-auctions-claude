"""How the bell lists a kind of email (REQ-23 AC4). Every kind's module says, in its `NOTICE`."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Notice:
    """`subject` names the table the kind's subject is a row of, which leads to its lot. `says`
    gives the notice's words from the lot's title, and whether the reader is its seller."""

    subject: Literal["bid", "auction", "order"]
    says: Callable[[str, bool], str]
