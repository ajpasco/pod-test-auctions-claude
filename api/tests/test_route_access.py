"""Every route checks who is calling, or is on a router named `public` (REQ-16 AC1)."""

import importlib
import pkgutil

from fastapi import APIRouter, Depends, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import iter_route_contexts

import app.routers
from app import dependencies
from app.main import app as lotline

CHECKS = {
    getattr(dependencies, name)
    for name in ("current_user", "require_admin")
    if hasattr(dependencies, name)
}


def calls(dependant: Dependant | None) -> set[object]:
    if dependant is None:
        return set()
    found: set[object] = {dependant.call}
    return found.union(*(calls(child) for child in dependant.dependencies))


def public_endpoints() -> set[object]:
    modules = (
        importlib.import_module(f"app.routers.{module.name}")
        for module in pkgutil.iter_modules(app.routers.__path__)
    )
    routers = [module.public for module in modules if hasattr(module, "public")]
    return {route.endpoint for router in routers for route in router.routes}


def unchecked(app: FastAPI) -> list[str]:
    public = public_endpoints()
    return [
        f"{route.methods} {route.path}"
        for route in iter_route_contexts(app.routes)
        if route.endpoint not in public
        and not CHECKS & calls(getattr(route, "dependant", None))
    ]


def test_every_route_has_an_access_check() -> None:
    paths = {route.path for route in iter_route_contexts(lotline.routes)}
    assert {"/api/me", "/healthz", "/healthz/worker", "/version"} <= paths
    assert unchecked(lotline) == []


def test_a_route_with_no_access_check_is_found() -> None:
    app = FastAPI(openapi_url=None)
    open_router, checked = (
        APIRouter(),
        APIRouter(dependencies=[Depends(dependencies.current_user)]),
    )

    @open_router.get("/api/open")
    async def read_open() -> None: ...

    @open_router.websocket("/open-socket")
    async def open_socket() -> None: ...

    @checked.get("/api/checked")
    async def read_checked() -> None: ...

    app.include_router(open_router)
    app.include_router(checked)
    assert unchecked(app) == ["{'GET'} /api/open", "None /open-socket"]
