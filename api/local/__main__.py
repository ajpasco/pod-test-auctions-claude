"""Runs the stand-ins: `python -m local`. `bin/dev` starts it."""

import importlib
import pkgutil
from urllib.parse import urlsplit

import uvicorn
from fastapi import FastAPI

import local
from app.settings import DatabaseSettings, load


def make_app() -> FastAPI:
    app = FastAPI(title="Lotline's local stand-ins")
    for module in pkgutil.iter_modules(local.__path__):
        if module.name != "__main__":
            router = getattr(
                importlib.import_module(f"local.{module.name}"), "router", None
            )
            if router:
                app.include_router(router)

    @app.get("/healthz")
    async def read_health() -> dict[str, str]:
        return {"status": "ok"}

    return app


if __name__ == "__main__":
    settings = load(DatabaseSettings)
    settings.refuse_outside_local("This stand-in")
    port = urlsplit(settings.local_services_url).port
    if not port:
        raise SystemExit("Set LOCAL_SERVICES_URL, or use bin/dev.")
    uvicorn.run(make_app(), host="127.0.0.1", port=port, log_level="warning")
