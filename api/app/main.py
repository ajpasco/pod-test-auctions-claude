"""Creates the API. Run it with `fastapi run` or `uvicorn app.main:app`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import observability
from app.accounts.errors import NotSignedIn
from app.db.engine import make_engine, make_sessions
from app.routers import health, me
from app.schemas.errors import ErrorOut
from app.settings import get_settings

settings = get_settings()
observability.start(settings)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    observability.start_logs()
    engine = make_engine(settings.database_url.get_secret_value())
    app.state.sessions = make_sessions(engine)
    yield
    await engine.dispose()


app = FastAPI(
    title="Lotline",
    lifespan=lifespan,
    # The schema is in openapi.json. The app itself does not publish it.
    openapi_url=None,
    # An endpoint's own name, unique across the app, names its function in the client.
    generate_unique_id_function=lambda route: route.name,
)
app.add_middleware(observability.RequestLog)

app.include_router(health.public)
app.include_router(me.router)


def refusal(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(ErrorOut(code=code, message=message).model_dump(), status)


@app.exception_handler(NotSignedIn)
async def not_signed_in(_request: Request, _error: NotSignedIn) -> JSONResponse:
    return refusal(401, "not_signed_in", "Sign in to continue.")


@app.exception_handler(Exception)
async def unexpected(_request: Request, _error: Exception) -> JSONResponse:
    """The answer to an error nothing else handles. It is still logged and sent to Sentry."""
    response = refusal(500, "unexpected", "That didn't go through. Try again.")
    # This answer is made outside RequestLog, which names every other one.
    response.headers["X-Request-ID"] = observability.request_id()
    return response
