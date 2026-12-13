from sqlalchemy import inspect, text

from app.database.db import Base, engine
from app.models import models

# Creates the new users table if it does not exist.
Base.metadata.create_all(bind=engine)

tables = ["tasks", "expenses", "memories", "documents"]

with engine.begin() as connection:
    inspector = inspect(connection)

    for table in tables:
        columns = [
            col["name"]
            for col in inspector.get_columns(table)
        ]

        if "user_id" not in columns:
            connection.execute(
                text(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER")
            )
            print(f"Added user_id to {table}")

print("LIFEWEAVE database migration completed.")