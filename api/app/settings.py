"""Settings from the environment. Nothing else in the app reads an environment variable."""

import os
from functools import lru_cache
from typing import Annotated, Literal
from urllib.parse import quote

from cryptography.fernet import Fernet
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    Field,
    SecretStr,
    ValidationError,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


def _fernet_key(value: SecretStr) -> SecretStr:
    Fernet(value.get_secret_value())
    return value


def _postgresql(value: SecretStr) -> SecretStr:
    if not value.get_secret_value().startswith(("postgresql://", "postgres://")):
        raise ValueError("not a PostgreSQL address")
    return value


Text = Annotated[str, Field(min_length=1)]
Secret = Annotated[SecretStr, Field(min_length=1)]


class DatabaseSettings(BaseSettings):
    """What the migrations need."""

    model_config = SettingsConfigDict(extra="ignore")

    # Unset means production, so forgetting it can never loosen anything.
    app_env: Annotated[
        Literal["production", "local"],
        BeforeValidator(lambda value: value or "production"),
    ] = "production"
    # Where the stand-ins in api/local/ answer. Refused outside local mode.
    local_services_url: str = ""
    database_url: Annotated[Secret, AfterValidator(_postgresql)]

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"

    def refuse_outside_local(self, what: str) -> None:
        """Stops the process unless APP_ENV is local."""
        if not self.is_local:
            raise SystemExit(
                f"{what} runs only on a developer's computer, with APP_ENV=local."
            )

    @model_validator(mode="after")
    def _stand_ins_are_local(self) -> DatabaseSettings:
        if self.local_services_url and not self.is_local:
            raise ValueError("LOCAL_SERVICES_URL is set and APP_ENV is not local")
        return self


class StorageSettings(DatabaseSettings):
    """What `bin/backup` needs on the computer that runs it."""

    r2_account_id: Text
    r2_access_key_id: Text
    r2_secret_access_key: Secret
    r2_bucket: Text

    @property
    def r2_endpoint(self) -> str:
        if self.local_services_url:
            return f"{self.local_services_url}/r2"
        return f"https://{quote(self.r2_account_id)}.r2.cloudflarestorage.com"


class Settings(StorageSettings):
    """What the API and the worker need. They do not start without every one."""

    app_host: Text
    api_host: Text
    release_commit: Text
    seal_key: Annotated[Secret, AfterValidator(_fernet_key)]
    csrf_secret: Annotated[SecretStr, Field(min_length=32)]
    mail_from: Text
    support_email: Text
    admin_email: Text
    postmark_api_token: Secret
    stripe_secret_key: Secret
    stripe_webhook_secret: Secret
    r2_public_bucket: Text
    r2_public_base_url: Text
    sentry_dsn_api: Text
    fingerprint_repo: Text
    fingerprint_repo_token: Secret

    @property
    def app_origin(self) -> str:
        """The front end's address, as a browser writes it in an Origin header."""
        return f"{'http' if self.is_local else 'https'}://{self.app_host.lower()}"


def load[S: BaseModel](kind: type[S]) -> S:
    """Reads the settings, or stops the process naming each wrong one and never its value."""
    try:
        return kind()
    except ValidationError as error:
        names = sorted(
            {
                str(problem["loc"][0]).upper()
                for problem in error.errors()
                if problem["loc"]
            }
            or {"LOCAL_SERVICES_URL (allowed only with APP_ENV=local)"}
        )
    raise SystemExit(f"Settings missing, empty or not valid: {', '.join(names)}")


@lru_cache
def get_settings() -> Settings:
    return load(Settings)


def inherited_environment() -> dict[str, str]:
    """What another program needs from this process: where programs and the home folder are."""
    return {name: os.environ[name] for name in ("PATH", "HOME") if name in os.environ}
