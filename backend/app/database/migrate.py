"""Lightweight in-place schema migrations for older LIFEWEAVE databases.

`Base.metadata.create_all()` creates missing tables but never adds columns to
tables that already exist. This module adds the `user_id` column (and its
index) that was introduced with authentication to pre-existing databases.

Works on both PostgreSQL and SQLite. Safe to run on every startup: it only
alters tables that lack the column.
"""

import time

from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.database.db import Base, engine
from app.models import models  # noqa: F401 - registers ORM models

TABLES = ["tasks", "expenses", "memories", "documents"]


def _create_tables(attempts: int = 5, delay_seconds: int = 2) -> None:
    """Create tables, retrying briefly while a managed database wakes up."""
    for attempt in range(1, attempts + 1):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError:
            if attempt == attempts:
                raise
            time.sleep(delay_seconds)


def ensure_schema() -> None:
    _create_tables()

    try:
        with engine.begin() as connection:
            inspector = inspect(connection)

            for table in TABLES:
                if not inspector.has_table(table):
                    continue

                columns = {col["name"] for col in inspector.get_columns(table)}

                if "user_id" not in columns:
                    connection.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
                    )
                    print(f"[migrate] Added user_id to {table}")

                connection.execute(
                    text(
                        f"CREATE INDEX IF NOT EXISTS ix_{table}_user_id "
                        f"ON {table} (user_id)"
                    )
                )
    except SQLAlchemyError as exc:  # pragma: no cover - defensive
        print(f"[migrate] Skipped schema migration: {exc}")


if __name__ == "__main__":
    ensure_schema()
    print("LIFEWEAVE database migration completed.")
