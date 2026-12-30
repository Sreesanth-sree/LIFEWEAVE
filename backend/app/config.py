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

# Keep the reported/logged environment consistent with the enforced mode.
if ON_RENDER:
    ENVIRONMENT = "production"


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

    if IS_PRODUCTION and not is_postgres:
        raise RuntimeError(
            "DATABASE_URL must be a PostgreSQL connection string "
            "(postgresql://...) in production."
        )

    return url


DATABASE_URL = _database_url()

# Optional libpq sslmode (e.g. "require") for managed PostgreSQL providers.
# Ignored when the URL already contains ?sslmode=...
DB_SSLMODE = (os.getenv("DB_SSLMODE") or "").strip()

SECRET_KEY = (os.getenv("JWT_SECRET_KEY") or DEFAULT_SECRET).strip()

MIN_PRODUCTION_SECRET_LENGTH = 32
INSECURE_SECRET_VALUES = {
    DEFAULT_SECRET.lower(),
    "change-me-to-a-long-random-string",
}

DEFAULT_DEV_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)
DEFAULT_RENDER_CORS_ORIGINS = ("https://lifeweave-frontend.onrender.com",)


def _cors_origins() -> list[str]:
    """Parse comma-separated origins, ignoring whitespace/trailing slashes."""
    raw = os.getenv("CORS_ORIGINS")

    defaults = (
        DEFAULT_RENDER_CORS_ORIGINS if ON_RENDER else DEFAULT_DEV_CORS_ORIGINS
    )

    if raw is None or not raw.strip():
        return list(defaults)

    origins = []
    for item in raw.split(","):
        # Browsers send the Origin header without a trailing slash.
        origin = item.strip().rstrip("/")
        if origin and origin not in origins:
            origins.append(origin)

    return origins or list(defaults)


CORS_ORIGINS = _cors_origins()

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES") or 60 * 24
)

MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB") or 10)
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

USE_TRANSFORMER = (os.getenv("USE_TRANSFORMER") or "0").strip() == "1"

if IS_PRODUCTION and (
    SECRET_KEY.lower() in INSECURE_SECRET_VALUES
    or len(SECRET_KEY) < MIN_PRODUCTION_SECRET_LENGTH
):
    location = "On Render" if ON_RENDER else "When ENVIRONMENT=production"
    raise RuntimeError(
        "JWT_SECRET_KEY must be set to a strong random value (at least "
        f"{MIN_PRODUCTION_SECRET_LENGTH} characters). {location}, add "
        "JWT_SECRET_KEY under Web Service -> Environment. Generate one with: "
        "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
