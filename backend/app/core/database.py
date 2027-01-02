"""FacePress — SQLAlchemy Base, Engine & Session Management (F2.2)."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime

from sqlalchemy import DateTime, Engine, Uuid, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


def utcnow() -> datetime:
    """Waktu UTC timezone-aware."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Base declarative class untuk seluruh model ORM FacePress."""


class TimestampMixin:
    """Kolom waktu standar UTC ``created_at`` dan ``updated_at``."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=text("now()"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        server_default=text("now()"),
        nullable=False,
    )


class CreatedAtMixin:
    """Kolom ``created_at`` untuk tabel append-only."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=text("now()"),
        nullable=False,
    )


UUID_PK_DEFAULT = text("gen_random_uuid()")
UuidType = Uuid(as_uuid=True)


def build_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Buat SQLAlchemy Engine PostgreSQL dengan ``pool_pre_ping`` aktif."""
    return create_engine(database_url, echo=echo, pool_pre_ping=True, future=True)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Buat sessionmaker standar (``autoflush=False``, ``expire_on_commit=False``)."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, class_=Session)


def session_dependency(factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Generator dependency FastAPI untuk satu transaksi/session per request."""
    session = factory()
    try:
        yield session
    finally:
        session.close()
