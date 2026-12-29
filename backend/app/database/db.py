from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import DATABASE_URL, DB_SSLMODE

_is_sqlite = DATABASE_URL.startswith("sqlite")
_is_postgres = DATABASE_URL.startswith(("postgresql://", "postgresql+"))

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

        if DB_SSLMODE and "sslmode=" not in DATABASE_URL:
            connect_args["sslmode"] = DB_SSLMODE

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
