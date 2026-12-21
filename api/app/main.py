"""Creates the API. Run it with `fastapi run` or `uvicorn app.main:app`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import observability, tasks
from app.accounts.errors import AccountsError
from app.admin.errors import AdminError
from app.auctions.errors import AuctionsError
from app.db.engine import make_engine, make_sessions
from app.listings.errors import ListingsError
from app.live import listener
from app.live.errors import LiveError
from app.live.hub import Hub
from app.log.errors import LogError
from app.notify.errors import NotifyError
from app.ops.errors import OpsError
from app.payments.errors import PaymentsError
from app.refusals import Refusal
from app.routers import (
    account,
    admin_accounts,
    admin_invites,
    admin_listings,
    admin_log,
    admin_ratings,
    auth,
    bid_logs,
    bids,
    email_confirmations,
    email_settings,
    featured,
    health,
    listing_drafts,
    listing_photos,
    listings,
    live,
    live_tickets,
    lots,
    me,
    my_bids,
    my_listings,
    orders,
    password_resets,
    payments,
    profiles,
    ratings,
    receipts,
    session,
    sign_up,
    stripe_webhook,
    watches,
)
from app.schemas.errors import ErrorOut, FieldErrorsOut
from app.settings import get_settings

settings = get_settings()
observability.start(settings)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    observability.start_logs()
    engine = make_engine(settings.database_url.get_secret_value())
    app.state.sessions = make_sessions(engine)
    app.state.live = Hub(app.state.sessions)
    listening = await listener.start(
        settings.database_url.get_secret_value(), app.state.live
    )
    yield
    await listener.stop(listening)
    await app.state.live.stop()
    await tasks.app.close_async()
    await engine.dispose()


app = FastAPI(
    title="Lotline",
    lifespan=lifespan,
    # The schema is in openapi.json. The app itself does not publish it.
    openapi_url=None,
    # An endpoint's own name, unique across the app, names its function in the client.
    generate_unique_id_function=lambda route: route.name,
    responses={"4XX": {"model": ErrorOut | FieldErrorsOut, "description": "Refused"}},
)
app.add_middleware(observability.RequestLog)

for router in (
    account.router,
    admin_accounts.router,
    admin_invites.router,
    admin_listings.router,
    admin_log.router,
    admin_ratings.router,
    auth.public,
    auth.router,
    bid_logs.public,
    bids.router,
    email_confirmations.public,
    email_confirmations.router,
    email_settings.router,
    featured.public,
    health.public,
    listing_drafts.router,
    listing_photos.router,
    listings.router,
    live.public,
    live_tickets.router,
    lots.public,
    me.router,
    my_bids.router,
    my_listings.router,
    orders.router,
    password_resets.public,
    payments.router,
    profiles.public,
    ratings.router,
    receipts.public,
    receipts.router,
    session.router,
    sign_up.public,
    stripe_webhook.public,
    watches.router,
):
    app.include_router(router)


def refusal(
    status: int, code: str, message: str, fields: dict[str, str] | None = None
) -> JSONResponse:
    answer = (
        FieldErrorsOut(code=code, message=message, fields=fields)
        if fields
        else ErrorOut(code=code, message=message)
    )
    return JSONResponse(answer.model_dump(), status)


@app.exception_handler(AccountsError)
@app.exception_handler(AdminError)
@app.exception_handler(AuctionsError)
@app.exception_handler(ListingsError)
@app.exception_handler(LiveError)
@app.exception_handler(LogError)
@app.exception_handler(NotifyError)
@app.exception_handler(OpsError)
@app.exception_handler(PaymentsError)
async def refused(_request: Request, error: Refusal) -> JSONResponse:
    """The answer to each area's own errors, from its `errors.py`."""
    return refusal(error.status, error.code, error.message, error.fields)


@app.exception_handler(RequestValidationError)
async def invalid(_request: Request, error: RequestValidationError) -> JSONResponse:
    """The answer to a request its model refuses. It repeats nothing that was sent."""
    fields: dict[str, str] = {}
    for problem in error.errors():
        # The first part says where the field was: the body, the query or the path.
        name = ".".join(str(part) for part in problem["loc"][1:]) or "request"
        fields.setdefault(name, problem["msg"])
    return refusal(422, "invalid_fields", next(iter(fields.values())), fields)


@app.exception_handler(Exception)
async def unexpected(_request: Request, _error: Exception) -> JSONResponse:
    """The answer to an error nothing else handles. It is still logged and sent to Sentry."""
    response = refusal(500, "unexpected", "That didn't go through. Try again.")
    # This answer is made outside RequestLog, which names every other one.
    response.headers["X-Request-ID"] = observability.request_id()
    return response
