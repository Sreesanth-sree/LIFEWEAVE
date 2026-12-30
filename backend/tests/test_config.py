import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
GOOD_SECRET = "test-only-random-secret-0123456789abcdefghijklmnopqrstuvwxyz"

CLEARED_KEYS = (
    "DATABASE_URL",
    "JWT_SECRET_KEY",
    "ENVIRONMENT",
    "RENDER",
    "CORS_ORIGINS",
    "DB_SSLMODE",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "MAX_UPLOAD_MB",
    "USE_TRANSFORMER",
)


def _run_config(overrides, code="import app.config"):
    env = os.environ.copy()
    env.update({key: "" for key in CLEARED_KEYS})
    env["PYTHONPATH"] = str(BACKEND_DIR)
    env.update(overrides)

    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(
    ("overrides", "expected_error"),
    [
        (
            {"RENDER": "true", "JWT_SECRET_KEY": GOOD_SECRET},
            "DATABASE_URL is not set",
        ),
        (
            {
                "RENDER": "true",
                "DATABASE_URL": "sqlite:///./x.db",
                "JWT_SECRET_KEY": GOOD_SECRET,
            },
            "SQLite is not supported",
        ),
        (
            {
                "RENDER": "true",
                "DATABASE_URL": "mysql://u:p@localhost/db",
                "JWT_SECRET_KEY": GOOD_SECRET,
            },
            "must be a PostgreSQL connection string",
        ),
        (
            {
                "RENDER": "true",
                "DATABASE_URL": "postgresql://u:p@localhost/db",
                "JWT_SECRET_KEY": "change-me-to-a-long-random-string",
            },
            "JWT_SECRET_KEY must be set to a strong random value",
        ),
        (
            {
                "RENDER": "true",
                "DATABASE_URL": "postgresql://u:p@localhost/db",
                "JWT_SECRET_KEY": "too-short",
            },
            "JWT_SECRET_KEY must be set to a strong random value",
        ),
        (
            {
                "ENVIRONMENT": "production",
                "DATABASE_URL": "sqlite:///./x.db",
                "JWT_SECRET_KEY": GOOD_SECRET,
            },
            "SQLite is not supported",
        ),
    ],
)
def test_production_configuration_guards(overrides, expected_error):
    result = _run_config(overrides)
    assert result.returncode != 0
    assert expected_error in (result.stdout + result.stderr)


def test_render_defaults_and_effective_environment():
    result = _run_config(
        {
            "RENDER": "true",
            "DATABASE_URL": "postgresql://u:p@localhost/db",
            "JWT_SECRET_KEY": GOOD_SECRET,
        },
        "import app.config as c; print(c.ENVIRONMENT, c.IS_PRODUCTION, c.CORS_ORIGINS)",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (
        "production True ['https://lifeweave-frontend.onrender.com']"
    )


def test_dev_cors_origins_are_normalized_and_deduplicated():
    result = _run_config(
        {
            "ENVIRONMENT": "development",
            "DATABASE_URL": "sqlite:///./x.db",
            "JWT_SECRET_KEY": GOOD_SECRET,
            "CORS_ORIGINS": (
                " https://lifeweave-frontend.onrender.com/ , "
                "http://localhost:5173, https://lifeweave-frontend.onrender.com "
            ),
        },
        "import app.config as c; print(c.ENVIRONMENT, c.IS_PRODUCTION, c.CORS_ORIGINS)",
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == (
        "development False "
        "['https://lifeweave-frontend.onrender.com', 'http://localhost:5173']"
    )
