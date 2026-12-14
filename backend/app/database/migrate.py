"""Lightweight in-place schema migrations for older LIFEWEAVE databases.

`Base.metadata.create_all()` creates missing tables but never adds columns to
tables that already exist. This module adds the `user_id` column that was
introduced with authentication to pre-existing databases.

Safe to run on every startup: it only alters tables that lack the column.
"""

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.database.db import Base, engine
from app.models import models  # noqa: F401 - registers ORM models

TABLES = ["tasks", "expenses", "memories", "documents"]


def ensure_schema() -> None:
    Base.metadata.create_all(bind=engine)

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
    except SQLAlchemyError as exc:  # pragma: no cover - defensive
        print(f"[migrate] Skipped schema migration: {exc}")


if __name__ == "__main__":
    ensure_schema()
    print("LIFEWEAVE database migration completed.")
