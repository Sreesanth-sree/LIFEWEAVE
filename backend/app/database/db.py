from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import DATABASE_URL, DB_SSLMODE

_is_sqlite = DATABASE_URL.startswith("sqlite")
_is_postgres = DATABASE_URL.startswith(("postgresql://", "postgresql+"))


def _is_external_render_host(url: str) -> bool:
    """Render's external Postgres URLs look like *.render.com (require SSL)."""
    try:
        host = (make_url(url).host or "").lower()
    except Exception:
        return False
    return host.endswith(".render.com")


_engine_kwargs = {}

if _is_sqlite:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # Tuned for managed PostgreSQL (Render, Railway, Supabase, ...).
    # pool_pre_ping drops stale connections after a database restart/idle.
    _engine_kwargs.update(
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=5,
        max_overflow=10,
    )

    if _is_postgres:
        connect_args = {"connect_timeout": 5}

        if "sslmode=" not in DATABASE_URL.lower():
            # Explicit DB_SSLMODE wins; otherwise Render's external URLs
            # (*.render.com) need SSL, while internal URLs do not.
            sslmode = DB_SSLMODE or (
                "require" if _is_external_render_host(DATABASE_URL) else ""
            )
            if sslmode:
                connect_args["sslmode"] = sslmode

        _engine_kwargs["connect_args"] = connect_args

engine = create_engine(DATABASE_URL, **_engine_kwargs)

SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
