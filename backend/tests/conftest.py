import os
import tempfile
from pathlib import Path

import pytest

# Configure an isolated test database and secret BEFORE importing the app.
TEST_DB = Path(tempfile.gettempdir()) / "lifeweave_test.db"

if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["JWT_SECRET_KEY"] = "lifeweave-test-secret-key-at-least-32-bytes-long"
os.environ["ENVIRONMENT"] = "development"
os.environ["USE_TRANSFORMER"] = "0"


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
