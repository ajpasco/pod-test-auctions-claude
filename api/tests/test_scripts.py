"""The release scripts, the skip rule for slow tests, and the kit's secret checks."""

import copy
import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.support.servers import ROOT, Recorder, run

COMMIT = "4f0c1d2"


def hosts(api: Recorder, web: Recorder) -> dict[str, str]:
    """What the release scripts need: the two addresses. Local mode uses http."""
    return {
        **{name: os.environ[name] for name in ("PATH", "HOME")},
        "APP_ENV": "local",
        "API_HOST": api.address,
        "APP_HOST": web.address,
    }


@pytest.fixture
def web() -> object:
    with Recorder() as server:
        yield server


def test_deployed_commit_prints_the_commit_both_apps_run(
    recorder: Recorder, web: Recorder
) -> None:
    recorder.answers["/version"] = web.answers["/version"] = (
        200,
        f'{{"commit":"{COMMIT}"}}',
    )
    done = run("bin/deployed-commit", env=hosts(recorder, web))
    assert (done.returncode, done.stdout) == (0, f"{COMMIT}\n")


@pytest.mark.parametrize(
    "answer", [(200, '{"commit":"0aa1bb2"}'), (500, ""), (200, "<html>a page</html>")]
)
def test_deployed_commit_fails_when_the_apps_differ(
    answer: tuple[int, str], recorder: Recorder, web: Recorder
) -> None:
    recorder.answers["/version"] = (200, f'{{"commit":"{COMMIT}"}}')
    web.answers["/version"] = answer
    done = run("bin/deployed-commit", env=hosts(recorder, web))
    assert done.returncode != 0
    assert done.stdout == ""
    assert done.stderr


def test_live_check_passes_when_all_is_healthy(
    recorder: Recorder, web: Recorder
) -> None:
    # No auction has closed yet. STR-35: it also verifies the newest closed auction's log.
    closed = "/api/lots?show=closed&sort=ending_soon&page=1"
    recorder.answers[closed] = (200, '{"lots":[],"page":1,"pages":1}')
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode == 0, done.stderr
    assert {path for _, path, _ in recorder.requests} == {
        "/healthz",
        "/healthz/worker",
        closed,
    }
    assert [path for _, path, _ in web.requests] == ["/healthz"]


@pytest.mark.parametrize(
    ("app", "path"),
    [("api", "/healthz"), ("api", "/healthz/worker"), ("web", "/healthz")],
)
def test_live_check_fails_when_one_is_not(
    app: str, path: str, recorder: Recorder, web: Recorder
) -> None:
    (recorder if app == "api" else web).answers[path] = (503, "{}")
    done = run("bin/live-check", env=hosts(recorder, web))
    assert done.returncode != 0
    assert path in done.stderr


@pytest.mark.parametrize("script", ["bin/deployed-commit", "bin/live-check"])
def test_release_scripts_name_a_missing_address(script: str) -> None:
    env = {name: os.environ[name] for name in ("PATH", "HOME")}
    done = run(script, env={**env, "APP_HOST": "example.com"})
    assert done.returncode != 0
    assert "API_HOST" in done.stderr


SKIPPED = "Slow tests skipped on GitHub; they run on this computer before each merge.\n"


@pytest.mark.parametrize(
    ("where", "on_github", "skipped"),
    [
        ("this computer", True, True),
        ("this computer", False, False),
        ("GitHub", True, False),
        ("GitHub", False, False),
    ],
)
def test_slow_tests_run_where_the_spec_says(
    where: str, on_github: bool, skipped: bool, tmp_path: Path
) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text(
        f"# Spec\n\nFull tests on: {where}\n\nThe line `Full tests on: GitHub` stays.\n"
    )
    env = {"PATH": os.environ["PATH"], "GITHUB_ACTIONS": "true" if on_github else ""}
    done = run("checks/skip-slow", str(spec), env=env)
    assert (done.returncode == 0) is skipped
    assert done.stdout == (SKIPPED if skipped else "")


def test_the_spec_is_read_on_every_run() -> None:
    script = (ROOT / "checks/test").read_text()
    assert "checks/skip-slow docs/spec.md" in script


def test_lint_skips_only_the_unfixed_pillow_advisory() -> None:
    """BUG-138: pillow's CVE-2026-137940 has no fixed version; BUG-139 removes the skip."""
    script = (ROOT / "checks/lint").read_text()
    audits = [line.split() for line in script.splitlines() if "pip-audit" in line]
    audits = [words for words in audits if words[0] != "#"]
    assert audits == [["uv", "run", "pip-audit", "--ignore-vuln", "CVE-2026-137940"]]


@pytest.fixture
def repository(tmp_path: Path) -> dict[str, str]:
    """An empty repository with the kit's hooks, and the environment to use it."""
    env = {
        **{name: os.environ[name] for name in ("PATH", "HOME")},
        "GIT_DIR": str(tmp_path / ".git"),
        "GIT_WORK_TREE": str(tmp_path),
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    for command in (
        ("git", "init", "--quiet", "--initial-branch=main"),
        ("git", "config", "core.hooksPath", str(ROOT / "hooks")),
        ("git", "commit", "--quiet", "--allow-empty", "--message=Start"),
    ):
        assert run(*command, env=env).returncode == 0
    return env


def test_a_made_up_secret_is_refused(repository: dict[str, str]) -> None:
    secret = "AKIA" + "MADEUPMADEUPMADE"
    Path(repository["GIT_WORK_TREE"], "notes.txt").write_text(f"key = {secret}\n")
    assert run("git", "add", "--all", env=repository).returncode == 0

    refused = run("git", "commit", "--message=Add notes", env=repository)
    assert refused.returncode != 0
    assert "possible secret" in refused.stderr
    assert secret not in refused.stderr

    # A commit made without the hook is still caught by the scan CI runs.
    hookless = (
        "git",
        "-c",
        "core.hooksPath=/dev/null",
        "commit",
        "--quiet",
        "--message=Notes",
    )
    assert run(*hookless, env=repository).returncode == 0
    scan = run("bash", "ci/secret-scan.sh", "--commits", "HEAD~1..HEAD", env=repository)
    assert scan.returncode == 1


def test_setup_installed_the_hooks() -> None:
    done = run("git", "config", "core.hooksPath", env=dict(os.environ))
    assert done.stdout == "hooks\n"


# STR-58: bin/api-compat, in a scratch repository with made-up schemas (REQ-31).

NEWEST = "release-2027-01-05-10"
OLDER = "release-2027-01-05-9"


def body(ref: str) -> dict[str, Any]:
    return {"content": {"application/json": {"schema": {"$ref": ref}}}}


def made_up_schema() -> dict[str, Any]:
    """A small published interface: lots, a bid and a watchlist."""
    lot = "#/components/schemas/LotOut"
    return {
        "openapi": "3.1.0",
        "info": {"title": "Made up", "version": "1"},
        "paths": {
            "/api/lots": {
                "get": {
                    "parameters": [
                        {
                            "name": "show",
                            "in": "query",
                            "required": False,
                            "schema": {"enum": ["live", "closed"], "type": "string"},
                        },
                        {
                            "name": "q",
                            "in": "query",
                            "required": False,
                            "schema": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                        },
                    ],
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"type": "array", "items": {"$ref": lot}}
                                }
                            }
                        }
                    },
                }
            },
            "/api/lots/{lot}/bids": {
                "post": {
                    "requestBody": {
                        "required": True,
                        **body("#/components/schemas/BidIn"),
                    },
                    "responses": {"201": body("#/components/schemas/BidOut")},
                },
                "delete": {"responses": {"204": {"description": "Withdrawn"}}},
            },
            "/api/watchlist": {"get": {"responses": {"200": body(lot)}}},
        },
        "components": {
            "schemas": {
                "LotOut": {
                    "type": "object",
                    "required": ["id", "title", "price_cents", "seller", "status"],
                    "properties": {
                        "id": {"type": "integer"},
                        "title": {"type": "string"},
                        "price_cents": {"type": "integer"},
                        "seller": {"$ref": "#/components/schemas/UserOut"},
                        "status": {
                            "enum": ["live", "sold", "unsold"],
                            "type": "string",
                        },
                    },
                },
                "UserOut": {
                    "type": "object",
                    "required": ["name"],
                    "properties": {"name": {"type": "string"}},
                },
                "BidIn": {
                    "type": "object",
                    "required": ["max_cents"],
                    "properties": {
                        "max_cents": {"type": "integer", "maximum": 100000000},
                        "note": {"type": "string", "maxLength": 200},
                        "kind": {"enum": ["proxy", "exact"], "type": "string"},
                    },
                },
                "BidOut": {
                    "type": "object",
                    "required": ["accepted"],
                    "properties": {"accepted": {"type": "boolean"}},
                },
            }
        },
    }


class Scratch:
    """A repository with its own `origin`, where release tags are made."""

    def __init__(self, root: Path) -> None:
        self.work = root / "work"
        self.origin = root / "origin.git"
        self.env = {
            **{name: os.environ[name] for name in ("PATH", "HOME")},
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        self.work.mkdir()
        self.git("init", "--quiet", "--bare", str(self.origin), cwd=root)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("remote", "add", "origin", str(self.origin))
        (self.work / "api").mkdir()

    def git(self, *args: str, cwd: Path | None = None) -> str:
        done = subprocess.run(
            ("git", *args),
            cwd=cwd or self.work,
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout

    def commit(self, schema: dict[str, Any] | None, exceptions: str = "") -> None:
        path = self.work / "api/openapi.json"
        if schema is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps(schema, indent=2))
        (self.work / "api/compat-exceptions.txt").write_text(exceptions)
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "--message=Change")

    def release(self, tag: str, schema: dict[str, Any] | None) -> None:
        """Tags a commit holding `schema` on `origin` only, as `./release` would."""
        self.commit(schema)
        self.git("push", "--quiet", "origin", f"HEAD:refs/tags/{tag}")

    def check(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            (str(ROOT / "bin/api-compat"),),
            cwd=self.work,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=300,
        )


@pytest.fixture
def scratch(tmp_path: Path) -> Scratch:
    return Scratch(tmp_path)


def changed(change: Callable[[dict[str, Any]], object]) -> dict[str, Any]:
    schema = copy.deepcopy(made_up_schema())
    change(schema)
    return schema


def models(schema: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = schema["components"]["schemas"]
    return found


def test_checks_types_runs_api_compat_after_the_contract_check() -> None:
    lines = [line.strip() for line in (ROOT / "checks/types").read_text().splitlines()]
    assert "bin/api-compat" in lines
    assert lines.index("bin/generate-client --check") < lines.index("bin/api-compat")


def test_an_added_endpoint_and_an_optional_field_pass(scratch: Scratch) -> None:
    scratch.release(NEWEST, made_up_schema())

    def add(schema: dict[str, Any]) -> None:
        schema["paths"]["/api/orders"] = {"get": {"responses": {"200": {}}}}
        models(schema)["LotOut"]["properties"]["ends_at"] = {"type": "string"}
        models(schema)["BidIn"]["properties"]["token"] = {"type": "string"}
        models(schema)["BidIn"]["properties"]["kind"]["enum"].append("sealed")

    scratch.commit(changed(add))
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert NEWEST in done.stdout


def remove_path(schema: dict[str, Any]) -> None:
    del schema["paths"]["/api/watchlist"]


def remove_method(schema: dict[str, Any]) -> None:
    del schema["paths"]["/api/lots/{lot}/bids"]["delete"]


def remove_status(schema: dict[str, Any]) -> None:
    responses = schema["paths"]["/api/lots/{lot}/bids"]["post"]["responses"]
    responses["200"] = responses.pop("201")


def remove_field(schema: dict[str, Any]) -> None:
    del models(schema)["LotOut"]["properties"]["title"]
    models(schema)["LotOut"]["required"].remove("title")


def optional_field(schema: dict[str, Any]) -> None:
    models(schema)["LotOut"]["required"].remove("price_cents")


def change_type(schema: dict[str, Any]) -> None:
    models(schema)["LotOut"]["properties"]["price_cents"]["type"] = "string"


def remove_query_value(schema: dict[str, Any]) -> None:
    schema["paths"]["/api/lots"]["get"]["parameters"][0]["schema"]["enum"].remove(
        "closed"
    )


def remove_request_value(schema: dict[str, Any]) -> None:
    models(schema)["BidIn"]["properties"]["kind"]["enum"].remove("exact")


def remove_response_value(schema: dict[str, Any]) -> None:
    models(schema)["LotOut"]["properties"]["status"]["enum"].remove("unsold")


def require_field(schema: dict[str, Any]) -> None:
    models(schema)["BidIn"]["required"].append("note")


def require_query(schema: dict[str, Any]) -> None:
    schema["paths"]["/api/lots"]["get"]["parameters"][1]["required"] = True


def tighten_limit(schema: dict[str, Any]) -> None:
    models(schema)["BidIn"]["properties"]["note"]["maxLength"] = 100


BREAKS = [
    (remove_path, "GET /api/watchlist", "removed path"),
    (remove_method, "DELETE /api/lots/{lot}/bids", "removed method"),
    (remove_status, "POST /api/lots/{lot}/bids", "removed success status 201"),
    (remove_field, "GET /api/lots", "removed response field [].title (200)"),
    (
        optional_field,
        "GET /api/lots",
        "response field [].price_cents (200) no longer always present",
    ),
    (
        change_type,
        "GET /api/lots",
        "changed type of response field [].price_cents (200): integer -> string",
    ),
    (
        remove_query_value,
        "GET /api/lots",
        'removed value "closed" from query value show',
    ),
    (
        remove_request_value,
        "POST /api/lots/{lot}/bids",
        'removed value "exact" from request field kind',
    ),
    (
        remove_response_value,
        "GET /api/lots",
        'removed value "unsold" from response field [].status (200)',
    ),
    (require_field, "POST /api/lots/{lot}/bids", "newly required request field note"),
    (require_query, "GET /api/lots", "newly required query value q"),
    (
        tighten_limit,
        "POST /api/lots/{lot}/bids",
        "tightened maxLength of request field note: 200 -> 100",
    ),
]


@pytest.mark.parametrize(("change", "endpoint", "named"), BREAKS)
def test_each_break_fails_and_is_named(
    change: Callable[[dict[str, Any]], None],
    endpoint: str,
    named: str,
    scratch: Scratch,
) -> None:
    scratch.release(NEWEST, made_up_schema())
    scratch.commit(changed(change))
    done = scratch.check()
    assert done.returncode != 0
    assert f"{endpoint}\t{named}" in done.stderr


def test_several_breaks_are_all_named(scratch: Scratch) -> None:
    scratch.release(NEWEST, made_up_schema())

    def break_all(schema: dict[str, Any]) -> None:
        for change in (remove_path, remove_field, change_type, remove_query_value):
            change(schema)
        require_field(schema)
        tighten_limit(schema)

    scratch.commit(changed(break_all))
    done = scratch.check()
    assert done.returncode != 0
    for change, endpoint, named in BREAKS:
        if change in (remove_path, remove_field, change_type, remove_query_value):
            assert f"{endpoint}\t{named}" in done.stderr
    assert "newly required request field note" in done.stderr
    assert "tightened maxLength of request field note" in done.stderr


def test_an_exception_naming_the_newest_tag_is_honoured(scratch: Scratch) -> None:
    scratch.release(OLDER, made_up_schema())
    scratch.release(NEWEST, made_up_schema())
    line = f"{NEWEST}\tGET /api/watchlist\tremoved path\tThe front end stopped using it"
    scratch.commit(changed(remove_path), exceptions=f"{line}\n")
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert line in done.stdout


def test_an_exception_naming_an_older_tag_is_stale(scratch: Scratch) -> None:
    scratch.release(OLDER, made_up_schema())
    scratch.release(NEWEST, made_up_schema())
    line = f"{OLDER}\tGET /api/watchlist\tremoved path\tThe front end stopped using it"
    scratch.commit(changed(remove_path), exceptions=f"{line}\n")
    done = scratch.check()
    assert done.returncode != 0
    assert "GET /api/watchlist\tremoved path" in done.stderr
    output = done.stdout + done.stderr
    assert "stale" in output
    assert line in output


def test_a_stale_line_alone_is_printed_and_passes(scratch: Scratch) -> None:
    scratch.release(OLDER, made_up_schema())
    scratch.release(NEWEST, made_up_schema())
    line = f"{OLDER}\tGET /api/watchlist\tremoved path\tGone last release"
    scratch.commit(made_up_schema(), exceptions=f"{line}\n")
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert "stale" in done.stdout
    assert line in done.stdout


def test_no_release_tag_says_so_and_passes(scratch: Scratch) -> None:
    scratch.commit(changed(remove_path))
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert "no release-* tag" in done.stdout


def test_a_failed_fetch_fails_plainly(scratch: Scratch, tmp_path: Path) -> None:
    scratch.release(NEWEST, made_up_schema())
    scratch.git("remote", "set-url", "origin", str(tmp_path / "missing.git"))
    scratch.commit(made_up_schema())
    done = scratch.check()
    assert done.returncode != 0
    assert "cannot reach GitHub to fetch release tags" in done.stderr
    assert "type error" not in done.stderr.lower()
    assert "TypeError" not in done.stderr


def test_a_baseline_without_a_schema_fails(scratch: Scratch) -> None:
    scratch.release(NEWEST, None)
    scratch.commit(made_up_schema())
    done = scratch.check()
    assert done.returncode != 0
    assert NEWEST in done.stderr
    assert "has no api/openapi.json" in done.stderr


def test_the_newest_tag_is_picked_by_version_order(scratch: Scratch) -> None:
    """By name, -9 sorts after -10. By version, -10 is newer and is the baseline."""
    scratch.release(NEWEST, changed(remove_path))
    scratch.release(OLDER, made_up_schema())
    scratch.commit(changed(remove_path))
    done = scratch.check()
    assert done.returncode == 0, done.stdout + done.stderr
    assert NEWEST in done.stdout


def test_references_are_resolved_before_comparing(scratch: Scratch) -> None:
    scratch.release(NEWEST, made_up_schema())

    def rename(schema: dict[str, Any]) -> None:
        models(schema)["UserOut"] = {
            "type": "object",
            "required": ["display_name"],
            "properties": {"display_name": {"type": "string"}},
        }

    scratch.commit(changed(rename))
    done = scratch.check()
    assert done.returncode != 0
    assert "GET /api/lots\tremoved response field [].seller.name (200)" in done.stderr
    assert "GET /api/watchlist\tremoved response field seller.name (200)" in done.stderr


def shallow_check(scratch: Scratch, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    """Runs bin/api-compat in a one-commit clone with no tags, as GitHub's checkout makes."""
    scratch.git("commit", "--quiet", "--allow-empty", "--message=Top")
    scratch.git("push", "--quiet", "origin", "HEAD:refs/heads/main")
    clone = tmp_path / "shallow"
    scratch.git(
        "clone",
        "--quiet",
        "--depth=1",
        "--no-tags",
        "--branch=main",
        f"file://{scratch.origin}",
        str(clone),
    )
    assert (
        scratch.git("rev-parse", "--is-shallow-repository", cwd=clone).strip() == "true"
    )
    return subprocess.run(
        (str(ROOT / "bin/api-compat"),),
        cwd=clone,
        env=scratch.env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def test_a_shallow_checkout_with_no_release_tag_passes(
    scratch: Scratch, tmp_path: Path
) -> None:
    scratch.commit(changed(remove_path))
    done = shallow_check(scratch, tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "no release-* tag" in done.stdout
    assert "cannot reach GitHub" not in done.stderr


def test_a_shallow_checkout_fetches_the_newest_tag(
    scratch: Scratch, tmp_path: Path
) -> None:
    scratch.release(NEWEST, made_up_schema())
    scratch.commit(changed(remove_path))
    done = shallow_check(scratch, tmp_path)
    assert done.returncode != 0
    assert "cannot reach GitHub" not in done.stderr
    assert NEWEST in done.stdout + done.stderr
    assert "removed path" in done.stderr


# STR-59: `./release merge` backs up before every release that changes any file (REQ-32, REQ-16).
# The comparison `./release` makes, run with the pattern `release.config` sets.

RELEASED = (
    "web/app/page.tsx",
    "api/alembic/versions/0001_start.py",
    "README.md",
    ".gitignore",
)


def release_pattern() -> str:
    lines = (ROOT / "release.config").read_text().splitlines()
    found = [
        line.partition("=")[2]
        for line in lines
        if line.startswith("release.migrations=")
    ]
    assert found == ["**/*"]
    return found[0]


def released(scratch: Scratch) -> None:
    """Commits a file in each kind of place and tags it as the last release."""
    for name in RELEASED:
        (scratch.work / name).parent.mkdir(parents=True, exist_ok=True)
        (scratch.work / name).write_text("released\n")
    scratch.git("add", "--all")
    scratch.git("commit", "--quiet", "--message=Released")
    scratch.git("tag", "release-2027-01-05-1")


def finds_a_change(scratch: Scratch) -> bool:
    pathspec = f":(top,glob){release_pattern()}"
    done = subprocess.run(
        ("git", "diff", "--quiet", "release-2027-01-05-1", "main", "--", pathspec),
        cwd=scratch.work,
        env=scratch.env,
        capture_output=True,
        text=True,
    )
    assert done.returncode in (0, 1), done.stderr
    return done.returncode == 1


@pytest.mark.parametrize(
    "name",
    [
        "web/app/page.tsx",
        "api/alembic/versions/0002_add.py",
        "README.md",
        "release.config",
        ".gitignore",
        "web/.env.example",
    ],
)
def test_a_release_that_changes_any_file_takes_a_backup(
    name: str, scratch: Scratch
) -> None:
    released(scratch)
    (scratch.work / name).parent.mkdir(parents=True, exist_ok=True)
    (scratch.work / name).write_text("changed\n")
    scratch.git("add", "--all")
    scratch.git("commit", "--quiet", "--message=Change one file")
    assert finds_a_change(scratch)


def test_a_release_that_changes_nothing_takes_no_backup(scratch: Scratch) -> None:
    released(scratch)
    assert not finds_a_change(scratch)
