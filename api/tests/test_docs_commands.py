"""Commands in the README and the deploy guide leave the shell where it started (BUG-7, BUG-182).

A bare `cd api && ...` moves the reader's shell into `api/`, so the next command,
written for the repository root, fails. Each `cd` must run in a subshell: `(cd api && ...)`.
"""

import re

import pytest

from tests.support.servers import ROOT

DOCS = ["README.md", "docs/deploy.md"]
FENCE = re.compile(r"^\s*```")
INLINE = re.compile(r"`([^`]+)`")


def commands(text: str) -> list[tuple[int, str]]:
    """Each line of a fenced block, and each inline code span outside one, with its line number."""
    found: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE.match(line):
            fenced = not fenced
        elif fenced:
            found.append((number, line.strip()))
        else:
            found.extend((number, span.strip()) for span in INLINE.findall(line))
    return found


def bare_cds(text: str) -> list[str]:
    return [f"line {n}: {c}" for n, c in commands(text) if re.match(r"cd\s", c)]


@pytest.mark.parametrize("doc", DOCS)
def test_every_cd_runs_in_a_subshell(doc: str) -> None:
    assert bare_cds((ROOT / doc).read_text()) == []


def test_the_check_finds_a_bare_cd_in_a_block_and_inline() -> None:
    text = "```\ncd api && uv sync\n(cd web && npm ci)\n```\nRun `cd api && x` now.\n"
    assert bare_cds(text) == ["line 2: cd api && uv sync", "line 5: cd api && x"]
