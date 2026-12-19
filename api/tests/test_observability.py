"""Sentry events and logs hold a user ID and no other personal data (REQ-16 AC9)."""

import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from tests.support.accounts import add_user, sign_in
from tests.support.servers import Recorder, port, running, status, wait_until

pytestmark = pytest.mark.anyio

PRIVATE = {
    "password": "pw-correct-horse",
    "maximum": "987654321",
    "link token": "lt-3f9c1e",
    "display name": "Priya Raman",
    "email": "priya.raman@example.com",
}


@pytest.mark.parametrize("path", ["/api/test/fail", "/api/test/fail-in-database"])
async def test_an_error_carries_no_private_value(
    path: str, db: AsyncSession, recorder: Recorder, tmp_path: Path
) -> None:
    user = await add_user(db, PRIVATE["display name"])
    headers = await sign_in(db, user)
    private = {**PRIVATE, "cookie": headers["Cookie"].partition("=")[2]}
    log = tmp_path / "api.log"
    address = f"http://127.0.0.1:{port(3)}"

    with running(
        *("uvicorn", "tests.support.failing_app:app", "--port", str(port(3))),
        env={"SENTRY_DSN_API": recorder.sentry_dsn},
        log=log,
    ):
        wait_until(lambda: status(f"{address}/healthz") == 200)
        async with httpx.AsyncClient() as browser:
            response = await browser.post(
                f"{address}{path}?token={private['link token']}",
                headers={**headers, "X-CSRF-Token": private["link token"]},
                json={
                    "password": private["password"],
                    "maximum": private["maximum"],
                    "token": private["link token"],
                    "email": private["email"],
                },
            )
        assert response.status_code == 500
        wait_until(lambda: len(recorder.sentry_events()) > 0)

    events = recorder.sentry_events()
    assert len(events) == 1
    assert events[0]["user"] == {"id": str(user.id)}
    sent = b"".join(body for _, _, body in recorder.requests).decode()
    written = log.read_text()
    for what, value in private.items():
        assert value not in sent, f"the {what} is in the Sentry event"
        assert value not in written, f"the {what} is in the logs"

    lines = [json.loads(line) for line in written.splitlines()]
    request = next(line for line in lines if line.get("path") == path)
    assert request["status"] == 500
    assert request["user_id"] == user.id
    assert request["request_id"] == response.headers["X-Request-ID"]
    assert any(
        path.rpartition("/")[2].replace("-", "_") in line.get("error", "")
        for line in lines
    )


async def test_request_ids_from_the_front_end_are_kept(
    client: httpx.AsyncClient,
) -> None:
    given = "0b0f5f0e-6a1c-4c8e-9a55-0f6f4f1c2d3e"
    kept = await client.get("/version", headers={"X-Request-ID": given})
    assert kept.headers["X-Request-ID"] == given

    replaced = await client.get(
        "/version", headers={"X-Request-ID": "priya@example.com"}
    )
    assert replaced.headers["X-Request-ID"] != "priya@example.com"
    assert len(replaced.headers["X-Request-ID"]) == len(given)


@pytest.mark.parametrize(
    "server",
    [("uvicorn", "app.main:app"), ("fastapi", "run", "app/main.py")],
    ids=["uvicorn", "fastapi-run"],
)
def test_no_server_logs_the_query_of_a_request(
    server: tuple[str, ...], tmp_path: Path
) -> None:
    log = tmp_path / "api.log"
    address = f"http://127.0.0.1:{port(3)}/version"
    with running(*server, "--port", str(port(3)), log=log):
        wait_until(lambda: status(f"{address}?token={PRIVATE['link token']}") == 200)
    written = log.read_text()
    assert PRIVATE["link token"] not in written
    assert '"path": "/version"' in written
