"""The checks every endpoint shares, tried on the test-only routes in `support/checks_app.py`."""

import os
from collections.abc import AsyncIterator

import pytest
from fastapi.routing import iter_route_contexts
from httpx import AsyncClient
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app import dependencies
from app.accounts import csrf
from app.db.models import User
from app.main import app as lotline
from tests.support import checks_app
from tests.support.accounts import add_user, sign_in
from tests.support.rows import every_row
from tests.test_route_access import calls

pytestmark = pytest.mark.anyio

ORIGIN = f"http://{os.environ['APP_HOST']}"

SIGNED_OUT = (401, "not_signed_in", "Sign in to continue.")
UNCONFIRMED = (403, "email_not_confirmed", "Confirm your email to bid or sell.")
SUSPENDED = (403, "account_suspended", "Your account is suspended.")
NOT_ADMIN = (403, "not_admin", "Only an admin can do that.")
PASSED = (200, None, None)


@pytest.fixture
async def browser() -> AsyncIterator[AsyncClient]:
    async for client in checks_app.browser():
        yield client


async def signed_in(db: AsyncSession, user: User) -> dict[str, str]:
    """The headers a signed-in browser sends with a change."""
    session = await sign_in(db, user)
    token = csrf.token_for(session["Cookie"].partition("=")[2])
    return {**session, "Origin": ORIGIN, "X-CSRF-Token": token}


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/signed-in", [SIGNED_OUT, PASSED, PASSED, PASSED, PASSED, PASSED]),
        ("/confirmed", [SIGNED_OUT, UNCONFIRMED, PASSED, PASSED, PASSED, PASSED]),
        ("/not-suspended", [SIGNED_OUT, PASSED, SUSPENDED, PASSED, PASSED, SUSPENDED]),
        ("/admin", [SIGNED_OUT, NOT_ADMIN, NOT_ADMIN, NOT_ADMIN, PASSED, SUSPENDED]),
    ],
)
async def test_each_access_check_refuses_with_its_own_code(
    path: str,
    expected: list[tuple[int, str | None, str | None]],
    browser: AsyncClient,
    db: AsyncSession,
) -> None:
    unconfirmed = await add_user(db, "Una Firmed")
    unconfirmed.email_confirmed_at = None
    suspended = await add_user(db, "Sue Spended")
    suspended.suspended_at = func.now()
    ordinary = await add_user(db, "Priya Raman")
    admin = await add_user(db, "Dana Whitfield")
    admin.is_admin = True
    suspended_admin = await add_user(db, "Adam Spended")
    suspended_admin.is_admin, suspended_admin.suspended_at = True, func.now()
    await db.commit()

    found = []
    for user in (None, unconfirmed, suspended, ordinary, admin, suspended_admin):
        headers = await sign_in(db, user) if user else {}
        response = await browser.get(path, headers=headers)
        body = response.json() if response.status_code != 200 else {}
        found.append((response.status_code, body.get("code"), body.get("message")))
    assert found == expected


async def test_a_change_from_the_apps_own_page_is_accepted(
    browser: AsyncClient, db: AsyncSession
) -> None:
    user = await add_user(db, "Priya Raman")
    headers = await signed_in(db, user)
    response = await browser.post("/change", headers=headers)
    assert response.status_code == 200
    await db.refresh(user)
    assert user.emails_off == ["changed"]


@pytest.mark.parametrize(
    ("header", "value", "code"),
    [
        ("Origin", "https://evil.example", "wrong_origin"),
        ("Origin", f"{ORIGIN}.evil.example", "wrong_origin"),
        ("Origin", "null", "wrong_origin"),
        ("Origin", None, "wrong_origin"),
        ("X-CSRF-Token", None, "wrong_csrf_token"),
        ("X-CSRF-Token", "", "wrong_csrf_token"),
        ("X-CSRF-Token", "made-up", "wrong_csrf_token"),
        ("X-CSRF-Token", "é", "wrong_csrf_token"),
        ("X-CSRF-Token", "another session", "wrong_csrf_token"),
    ],
)
async def test_a_change_from_elsewhere_is_refused(
    header: str, value: str | None, code: str, browser: AsyncClient, db: AsyncSession
) -> None:
    user = await add_user(db, "Priya Raman")
    headers = await signed_in(db, user)
    if value == "another session":
        # The same person on another device still has another token.
        value = (await signed_in(db, user))[header]
        assert value != headers[header]
    sent = {name: text.encode() for name, text in headers.items() if name != header}
    if value is not None:
        sent[header] = value.encode()

    before = await every_row(db)
    response = await browser.post("/change", headers=sent)
    assert response.status_code == 403
    assert response.json()["code"] == code
    assert await every_row(db) == before


async def test_a_signed_out_change_needs_only_the_right_origin(
    browser: AsyncClient,
) -> None:
    ended = {"Cookie": "lotline_session=ended"}
    for headers in ({}, ended):
        right = await browser.post(
            "/change-signed-out", headers={**headers, "Origin": ORIGIN}
        )
        assert right.status_code == 200
        wrong = await browser.post(
            "/change-signed-out", headers={**headers, "Origin": "https://evil.example"}
        )
        assert wrong.status_code == 403
        assert wrong.json()["code"] == "wrong_origin"


async def test_a_stub_keeps_its_checks_then_refuses(
    browser: AsyncClient, db: AsyncSession
) -> None:
    headers = await signed_in(db, await add_user(db, "Priya Raman"))
    before = await every_row(db)
    assert (await browser.post("/stub")).status_code == 401
    session_only = {"Cookie": headers["Cookie"]}
    assert (await browser.post("/stub", headers=session_only)).status_code == 403
    response = await browser.post("/stub", headers=headers)
    assert response.status_code == 501
    assert response.json() == {
        "code": "not_available",
        "message": "This is not available yet.",
    }
    assert await every_row(db) == before


async def test_each_wrong_field_has_its_own_message(browser: AsyncClient) -> None:
    right = await browser.post("/fields", json={"title": "Leica", "stars": 5})
    assert right.json() == "Leica"

    response = await browser.post("/fields", json={"title": "pw-horse", "stars": "no"})
    assert response.status_code == 422
    assert response.json() == {
        "code": "invalid_fields",
        "message": "Enter a title.",
        "fields": {"title": "Enter a title.", "stars": "Choose 1 to 5 stars."},
    }
    missing = await browser.post("/fields", json={"title": "Leica"})
    assert missing.status_code == 422
    assert list(missing.json()["fields"]) == ["stars"]


async def test_an_account_over_its_limit_is_refused(
    browser: AsyncClient, db: AsyncSession
) -> None:
    priya = await sign_in(db, await add_user(db, "Priya Raman"))
    theo = await sign_in(db, await add_user(db, "Theo Lind"))
    answers = [await browser.get("/limited", headers=priya) for _ in range(4)]
    assert [answer.status_code for answer in answers] == [200, 200, 200, 429]
    assert answers[-1].json() == {"code": "too_many_tests", "message": "Too many."}
    assert (await browser.get("/limited", headers=theo)).status_code == 200


def test_every_endpoint_that_changes_data_has_the_csrf_check() -> None:
    """Only Stripe's webhook has none: it checks Stripe's signature instead."""
    unchecked = {
        route.path
        for route in iter_route_contexts(lotline.routes)
        if (route.methods or set()) & {"POST", "PUT", "PATCH", "DELETE"}
        and dependencies.csrf_check not in calls(getattr(route, "dependant", None))
    }
    assert unchecked == {"/api/stripe/webhook"}
