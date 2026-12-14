"""SQLAlchemy database engine, session factory, and Base class with resilient fallback."""

from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import PROJECT_ROOT, get_settings

logger = logging.getLogger("disastero.db")


class Base(DeclarativeBase):
    pass


def _sqlite_fallback_url() -> str:
    db_dir = PROJECT_ROOT / "data"
    db_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{(db_dir / 'disastero.db').as_posix()}"


def _normalize_database_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if not url:
        return _sqlite_fallback_url()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    if ".supabase." in url and "sslmode=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"
    return url


def _make_engine(url: str):
    is_sqlite = url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {"connect_timeout": 6}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True, future=True)


_initial_url = _normalize_database_url(get_settings().DATABASE_URL)
engine = _make_engine(_initial_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
database_status: dict[str, str] = {
    "mode": "sqlite" if _initial_url.startswith("sqlite") else "postgresql",
    "note": "",
}


def ensure_working_engine() -> None:
    """Verify configured DB connectivity at startup; fall back to local SQLite if unreachable."""
    global engine, SessionLocal
    if database_status["mode"] == "sqlite":
        return
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database_status["note"] = "Connected to configured PostgreSQL database."
    except Exception as exc:
        logger.warning(
            "Configured PostgreSQL unreachable (%s); falling back to local SQLite. "
            "If using Supabase on IPv4/Render, use the Session Pooler URI.",
            type(exc).__name__,
        )
        fallback_url = _sqlite_fallback_url()
        engine = _make_engine(fallback_url)
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
        database_status["mode"] = "sqlite_fallback"
        database_status["note"] = (
            f"External PostgreSQL unreachable ({type(exc).__name__}); active on local SQLite fallback."
        )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
