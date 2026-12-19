"""The checks behind `bin/rules`. Each prints the rules file and rule number it enforces.

Files come from git, so ignored ones are left out and new ones are not. A pattern check looks at
one file's text. Imports and migrations are read as Python.
"""

import ast
import re
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

FASTAPI, NEXTJS = "rules/fastapi.md", "rules/nextjs.md"
CODE = r"\.(ts|tsx|js|jsx|mjs|mts)$"

# (rules file, rule, files it covers, files it leaves out, what must not appear)
PATTERNS = [
    (FASTAPI, 5, r"^api/app/.*\.py$", r"^api/app/(auctions|log)/", r"(?<!class )\b(Bid|LogEntry)\("),
    (FASTAPI, 7, r"^api/app/.*\.py$", r"^api/app/tasks\.py$", r"@app\.(task|periodic)\b"),
    (
        *(FASTAPI, 9, r"^api/app/.*\.py$", r"^api/app/(notify/|settings\.py$)"),
        r"postmarkapp\.com|postmark_api_token",
    ),
    (
        *(FASTAPI, 9, r"^api/app/.*\.py$", r"^api/app/(log/|settings\.py$)"),
        r"api\.github\.com|fingerprint_repo_token",
    ),
    (
        *(FASTAPI, 12, r"^api/(app|alembic)/.*\.py$", None),
        r"""(?x) _cents\b ["']? \s* (:[^=\n]*=|=|,) [^=]{0,60}? \b(Float|Numeric)\b""",
    ),
    (FASTAPI, 13, r"^api/app/auctions/.*\.py$", None, r"\bdatetime\.(now|utcnow)\("),
    (
        *(FASTAPI, 16, r"^api/app/.*\.py$", None),
        r"(?i)\b(UPDATE|DELETE\s+FROM)\s+(log_entries|admin_actions)\b",
    ),
    (
        *(FASTAPI, 16, r"^api/app/.*\.py$", None),
        r"\b(update|delete)\(\s*(\w+\.)?(LogEntry|AdminAction)\b"
        r"|\b(LogEntry|AdminAction)\b[^\n]*\.(update|delete)\(",
    ),
    (
        *(FASTAPI, 18, r"^(bin/|checks/|\.github/workflows/|docs/deploy\.md$)", r"^bin/rules\.py$"),
        r"\balembic\s+(upgrade|downgrade)\s+head\b(?!s)",
    ),
    (FASTAPI, 21, r"^api/app/.*\.py$", r"^api/app/settings\.py$", r"\bos\.(environ|getenv)\b"),
    (FASTAPI, 23, r"^api/.*\.py$", r"^api/(app/observability\.py$|tests/)", r"sentry_sdk\.init\("),
    (FASTAPI, 26, r"^api/app/.*\.py$", r"^api/app/worker\.py$", r"noqa:.*\bBLE001\b"),
    (NEXTJS, 3, r"^web/(app|components|lib)/.*" + CODE, r"^web/lib/api/", r"\bfetch\("),
    (NEXTJS, 5, r"^web/.*" + CODE, r"^web/(lib/live\.ts$|tests/|e2e/)", r"\bnew WebSocket\("),
    (NEXTJS, 8, r"^web/.*" + CODE, None, r"""["']use server["']"""),
    (
        *(NEXTJS, 9, r"^web/.*" + CODE, None),
        r"""["']use cache\b|\bunstable_cache\b|\bexport const revalidate\b""",
    ),
    (
        *(NEXTJS, 12, r"^web/.*" + CODE, r"^web/lib/format\.ts$"),
        r"\bIntl\.(NumberFormat|DateTimeFormat)\b|\.(toLocaleString|toFixed)\(",
    ),
    (
        *(NEXTJS, 13, r"^web/(app|components|lib|styles)/.*\.(css|ts|tsx)$"),
        r"^web/(styles/tokens\.css$|lib/api/generated/)",
        r"#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b|\b(rgb|hsl)a?\(",
    ),
    (
        *(NEXTJS, 13, r"^web/.*\.css$", r"^web/styles/tokens\.css$"),
        r"\b(font-family|font-size|border-radius|box-shadow)\s*:"
        r"(?!\s*(var\(--[\w-]+\)|inherit|0|none)\s*(;|\}|$))",
    ),
    (
        *(NEXTJS, 14, r"^web/.*" + CODE),
        r"^web/(lib/env\.ts|next\.config\.ts|playwright\.config\.ts)$|^web/(tests|e2e)/"
        r"|^web/openapi-ts\.config\.ts$",
        r"\bprocess\.env\b",
    ),
    (NEXTJS, 14, r"^web/", r"^web/package-lock\.json$", r"NEXT_PUBLIC_"),
    (
        *(NEXTJS, 14, r"^web/.*" + CODE, r"^web/(lib/public-env\.ts$|e2e/)"),
        r"\bdocumentElement\.dataset\b",
    ),
    (NEXTJS, 15, r"^web/.*" + CODE, None, r"""["']next/(legacy/)?image["']"""),
    (
        *(NEXTJS, 17, r"^web/.*" + CODE),
        r"^web/(instrumentation(-client)?\.ts|sentry\.[\w.]+\.config\.ts)$",
        r"\bSentry\.init\(",
    ),
]

# Where each package may be imported: (rule, files covered, files left out, modules)
IMPORTS = [
    (3, r"^api/app/(routers|schemas)/", None, ("sqlalchemy", "app.db")),
    (5, r"^api/app/(admin/|routers/admin[^/]*\.py$)", None, ("app.auctions.bidding",)),
    (9, r"^api/app/", r"^api/app/payments/", ("stripe",)),
    (9, r"^api/app/", r"^api/app/storage\.py$", ("boto3",)),
]

ROUTE_FILES = re.compile(
    r"(page|layout|template|loading|error|not-found|global-error|default)\.tsx"
    r"|route\.ts|(sitemap|robots|manifest)\.ts|favicon\.ico|[\w.-]+\.module\.css"
    r"|(icon|apple-icon|opengraph-image|twitter-image)\d*\.(tsx|ico|png|jpg|jpeg|gif|svg)"
)
KEBAB = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


class Repository:
    def __init__(self, root: Path) -> None:
        self.root = root
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.files = sorted(
            name for name in set(listed.split("\0")) if name and (root / name).is_file()
        )

    def matching(self, covered: str, left_out: str | None = None) -> Iterator[tuple[str, str]]:
        """The name and text of each file covered. A file that is not text is passed over."""
        for name in self.files:
            if re.search(covered, name) and not (left_out and re.search(left_out, name)):
                try:
                    yield name, (self.root / name).read_text()
                except UnicodeDecodeError:
                    continue


Problem = tuple[str, int, str, int, str]


def patterns(repository: Repository) -> Iterator[Problem]:
    for source, rule, covered, left_out, banned in PATTERNS:
        for name, text in repository.matching(covered, left_out):
            for found in re.finditer(banned, text):
                line = text.count("\n", 0, found.start()) + 1
                yield source, rule, name, line, f"has {found.group().strip()!r}"


def imported(tree: ast.AST) -> Iterator[tuple[int, str]]:
    """Every module a file imports, with `from a import b` read as both a and a.b."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from ((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            yield node.lineno, module
            yield from ((node.lineno, f"{module}.{alias.name}") for alias in node.names)


def within(module: str, package: str) -> bool:
    return module == package or module.startswith(f"{package}.")


def python_files(repository: Repository) -> Iterator[Problem]:
    for name, text in repository.matching(r"^api/(app|alembic/versions)/.*\.py$"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue  # Ruff reports it.
        for line, module in imported(tree):
            for rule, covered, left_out, banned in IMPORTS:
                if re.search(covered, name) and not (left_out and re.search(left_out, name)):
                    if any(within(module, package) for package in banned):
                        yield FASTAPI, rule, name, line, f"imports {module}"
            if name.startswith("api/app/db/") and within(module, "app"):
                if not within(module, "app.db") and module != "app":
                    yield FASTAPI, 6, name, line, f"imports {module}"
        if name.startswith("api/alembic/versions/") and not has_downgrade(tree):
            yield FASTAPI, 15, name, 1, "has no working downgrade"


def has_downgrade(tree: ast.Module) -> bool:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "downgrade":
            return any(
                not isinstance(step, ast.Pass)
                and not (isinstance(step, ast.Expr) and isinstance(step.value, ast.Constant))
                for step in node.body
            )
    return False


def procrastinate_head(repository: Repository) -> Iterator[Problem]:
    name = "api/alembic/procrastinate-head.txt"
    config = Config(Path(__file__).parents[1] / "api/alembic.ini")
    newest = {
        head
        for head in ScriptDirectory.from_config(config).get_heads()
        if head.startswith("procrastinate_")
    }
    file = repository.root / name
    written = file.read_text().strip() if file.is_file() else "nothing"
    if {written} != newest:
        yield FASTAPI, 17, name, 1, f"says {written}, and the package has {', '.join(newest)}"


def route_files(repository: Repository) -> Iterator[Problem]:
    for name in repository.files:
        if name.startswith("web/app/") and not ROUTE_FILES.fullmatch(Path(name).name):
            yield NEXTJS, 1, name, 1, "is not a route file"


def verifier_imports(repository: Repository) -> Iterator[Problem]:
    statement = r"""(?:\bfrom|\bimport|\bimport\(|\brequire\()\s*["']([^"']+)["']"""
    home = Path("web/lib/verify")
    for name, text in repository.matching(r"^web/lib/verify/.*" + CODE):
        for found in re.finditer(statement, text):
            target = found.group(1)
            line = text.count("\n", 0, found.start()) + 1
            inside = target.startswith(".") and Path(name).parent.joinpath(target).resolve(
            ).is_relative_to(home.resolve())
            if not inside:
                yield NEXTJS, 7, name, line, f"imports {target}"


def web_names(repository: Repository) -> Iterator[Problem]:
    for name in repository.files:
        path = Path(name)
        if name.startswith("web/app/"):
            # Next.js's own folder syntax is set aside: (group), [param], @slot and (.), (..).
            folders = [re.sub(r"^(\(\.+\))+|[()\[\]@.]", "", part) for part in path.parts[2:-1]]
            wrong = [part for part in folders if part and not KEBAB.fullmatch(part)]
        elif name.startswith(("web/components/", "web/lib/")) and "/generated/" not in name:
            parts = [*path.parts[2:-1], path.name.split(".")[0]]
            wrong = [part for part in parts if not KEBAB.fullmatch(part)]
        else:
            continue
        if wrong:
            yield NEXTJS, 11, name, 1, f"has a name that is not kebab-case: {', '.join(wrong)}"
        if name.startswith("web/components/") and re.search(r"(?<!\.module)\.css$", name):
            yield NEXTJS, 11, name, 1, "is not a CSS Module"


def server_only(repository: Repository) -> Iterator[Problem]:
    for name, text in repository.matching(r"^web/lib/env\.ts$"):
        if not re.search(r"""^import ["']server-only["']""", text, re.MULTILINE):
            yield NEXTJS, 14, name, 1, "does not import server-only"


CHECKS: list[Callable[[Repository], Iterator[Problem]]] = [
    patterns,
    python_files,
    procrastinate_head,
    route_files,
    verifier_imports,
    web_names,
    server_only,
]


def main(root: str) -> int:
    repository = Repository(Path(root))
    problems = sorted({problem for check in CHECKS for problem in check(repository)})
    for source, rule, name, line, problem in problems:
        print(f"{source} rule {rule}: {name}:{line} {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
