import os
import tempfile
from pathlib import Path

import pytest

# If TEST_DATABASE_URL is provided (CI / local PostgreSQL) run the suite
# against PostgreSQL, exactly like production. Otherwise use a throwaway
# SQLite file so the tests work anywhere with zero setup.
TEST_DATABASE_URL = (os.environ.get("TEST_DATABASE_URL") or "").strip()
USING_POSTGRES = bool(TEST_DATABASE_URL)

if USING_POSTGRES:
    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    TEST_DB = None
else:
    TEST_DB = Path(tempfile.gettempdir()) / "lifeweave_test.db"

    if TEST_DB.exists():
        TEST_DB.unlink()

    os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

os.environ["JWT_SECRET_KEY"] = "lifeweave-test-secret-key-at-least-32-bytes-long"
os.environ["ENVIRONMENT"] = "development"
os.environ["USE_TRANSFORMER"] = "0"
# Trailing slash + whitespace check how CORS origins are normalized.
os.environ["CORS_ORIGINS"] = (
    "https://lifeweave-frontend.onrender.com/, http://localhost:5173"
)


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.database.db import Base, engine
    from app.models import models  # noqa: F401 - registers models
    from app.main import app

    if USING_POSTGRES:
        # Start from a clean test database (only ever point TEST_DATABASE_URL
        # at a disposable database).
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

    with TestClient(app) as test_client:
        yield test_client

    if USING_POSTGRES:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
    elif TEST_DB is not None and TEST_DB.exists():
        engine.dispose()
        TEST_DB.unlink()
