"""The tables. No business rules."""

from datetime import datetime
from typing import ClassVar

from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Text,
    false,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map: ClassVar = {
        int: BigInteger,
        str: Text,
        datetime: DateTime(timezone=True),
    }


class User(Base):
    """An account. Deleting one clears the personal fields and keeps the row."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    email: Mapped[str | None]
    display_name: Mapped[str | None]
    password_hash: Mapped[str | None]
    email_confirmed_at: Mapped[datetime | None]
    is_admin: Mapped[bool] = mapped_column(server_default=false())
    suspended_at: Mapped[datetime | None]
    # The kinds of email this person has turned off.
    emails_off: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default=text("'{}'")
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    deleted_at: Mapped[datetime | None]


Index("users_email_key", func.lower(User.email), unique=True)
Index("users_display_name_key", func.lower(User.display_name), unique=True)


class Session(Base):
    """A signed-in browser. Only the hash of its token is stored."""

    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    expires_at: Mapped[datetime]


class WorkerHeartbeat(Base):
    """When each worker was last seen, and whether its silence has been reported."""

    __tablename__ = "worker_heartbeats"

    worker: Mapped[str] = mapped_column(primary_key=True)
    last_seen_at: Mapped[datetime]
    stale_reported_at: Mapped[datetime | None]


class OpsRun(Base):
    """One backup or restore test."""

    __tablename__ = "ops_runs"
    __table_args__ = (
        CheckConstraint("kind IN ('backup', 'restore_test')", "ops_runs_kind_check"),
        CheckConstraint("result IN ('passed', 'failed')", "ops_runs_result_check"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    kind: Mapped[str]
    started_at: Mapped[datetime]
    finished_at: Mapped[datetime | None]
    result: Mapped[str | None]
    stored_file: Mapped[str | None]
