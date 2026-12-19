"""The background tasks. Each is declared here, takes row IDs, calls one function in an area
package and gives the same result when run twice."""

from procrastinate import App, PsycopgConnector

from app.settings import get_settings


def make_app(database_url: str) -> App:
    return App(connector=PsycopgConnector(conninfo=database_url))


app = make_app(get_settings().database_url.get_secret_value())
