"""Central configuration, loaded from environment variables (.env supported)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env regardless of the process working directory.
load_dotenv(BASE_DIR / ".env")

DEFAULT_SECRET = "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT"

# Used only when DATABASE_URL is not set in development.
DEFAULT_LOCAL_DATABASE_URL = (
    "postgresql://postgres:postgres@localhost:5432/lifeweave"
)

ENVIRONMENT = (os.getenv("ENVIRONMENT") or "development").strip().lower()

# Render sets RENDER=true automatically for every deployed service. Treat it as
# production so a missing DATABASE_URL fails loudly instead of silently
# connecting to localhost:5432 (which always fails on Render).
ON_RENDER = (os.getenv("RENDER") or "").strip().lower() == "true"
IS_PRODUCTION = ON_RENDER or ENVIRONMENT in {"production", "prod"}


def _database_url() -> str:
    """Return a SQLAlchemy URL, normalizing Render/Heroku style URLs."""
    url = (os.getenv("DATABASE_URL") or "").strip()

    # Tolerate values pasted with matching surrounding quotes.
    if len(url) >= 2 and url[0] == url[-1] and url[0] in {'"', "'"}:
        url = url[1:-1].strip()

    if not url:
        if IS_PRODUCTION:
            raise RuntimeError(
                "DATABASE_URL is not set. On Render, open your Web Service -> "
                "Environment -> add DATABASE_URL using the Internal Database URL "
                "from your Render Postgres (Postgres -> Connect); if the service "
                "is not in the same region as the database, use the External "
                "Database URL instead. Then redeploy."
            )
        url = DEFAULT_LOCAL_DATABASE_URL

    # Render/Heroku hand out postgres:// but SQLAlchemy needs postgresql://
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    is_postgres = url.startswith(("postgresql://", "postgresql+"))

    if not is_postgres and url.startswith("sqlite"):
        if IS_PRODUCTION:
            raise RuntimeError(
                "SQLite is not supported when ENVIRONMENT=production. "
                "Set DATABASE_URL to a PostgreSQL connection string."
            )

        # Make relative SQLite paths independent of the current directory.
        if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            path = url[len("sqlite:///"):]
            if path and not os.path.isabs(path):
                return "sqlite:///" + (BASE_DIR / path).resolve().as_posix()

    return url


DATABASE_URL = _database_url()

# Optional libpq sslmode (e.g. "require") for managed PostgreSQL providers.
# Ignored when the URL already contains ?sslmode=...
DB_SSLMODE = (os.getenv("DB_SSLMODE") or "").strip()

SECRET_KEY = (os.getenv("JWT_SECRET_KEY") or DEFAULT_SECRET).strip()

CORS_ORIGINS = [
    origin.strip()
    for origin in (os.getenv("CORS_ORIGINS") or "http://localhost:5173").split(",")
    if origin.strip()
]

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES") or 60 * 24
)

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB") or 10)
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

USE_TRANSFORMER = (os.getenv("USE_TRANSFORMER") or "0").strip() == "1"

if IS_PRODUCTION and SECRET_KEY == DEFAULT_SECRET:
    location = "On Render" if ON_RENDER else "When ENVIRONMENT=production"
    raise RuntimeError(
        f"JWT_SECRET_KEY must be set to a strong random value. {location}, "
        "add JWT_SECRET_KEY under Web Service -> Environment. Generate one with: "
        "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
