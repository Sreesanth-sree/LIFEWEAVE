"""Central configuration, loaded from environment variables (.env supported)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env regardless of the process working directory.
load_dotenv(BASE_DIR / ".env")

DEFAULT_SECRET = "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT"


def _database_url() -> str:
    """Return a SQLAlchemy URL, fixing common deployment quirks."""
    url = (os.getenv("DATABASE_URL") or "").strip()

    if not url:
        return f"sqlite:///{(BASE_DIR / 'lifeweave.db').as_posix()}"

    # Render/Heroku hand out postgres:// but SQLAlchemy needs postgresql://
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]

    # Make relative SQLite paths independent of the current directory.
    if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
        path = url[len("sqlite:///"):]
        if path and not os.path.isabs(path):
            return "sqlite:///" + (BASE_DIR / path).resolve().as_posix()

    return url


DATABASE_URL = _database_url()

ENVIRONMENT = (os.getenv("ENVIRONMENT") or "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT in {"production", "prod"}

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
    raise RuntimeError(
        "JWT_SECRET_KEY must be set to a strong random value when "
        "ENVIRONMENT=production. Generate one with: "
        "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
