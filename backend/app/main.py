from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import CORS_ORIGINS, ENVIRONMENT, MAX_UPLOAD_MB
from app.database.db import engine
from app.database.migrate import ensure_schema
from app.models import models  # noqa: F401 - registers ORM models
from app.routes import (
    auth,
    assistant,
    documents,
    planner,
    memory,
    expenses,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Log the target database (password hidden) to make Render deploys easier
    # to diagnose in the instance logs.
    print(
        "[startup] database: "
        f"{engine.url.render_as_string(hide_password=True)} "
        f"(environment={ENVIRONMENT})"
    )
    print(f"[startup] CORS allowed origins: {CORS_ORIGINS}")
    # Create missing tables and apply small in-place migrations on startup.
    ensure_schema()
    yield


app = FastAPI(
    title="LIFEWEAVE API",
    version="1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
print(
    "[diagnostic] Actual CORS middleware:",
    [
        {
            "class": middleware.cls.__name__,
            "kwargs": middleware.kwargs,
        }
        for middleware in app.user_middleware
        if middleware.cls.__name__ == "CORSMiddleware"
    ],
)
for r in (
    auth,
    assistant,
    documents,
    planner,
    memory,
    expenses,
):
    app.include_router(r.router)


@app.get("/")
def root():
    return {"app": "LIFEWEAVE", "status": "running"}


@app.get("/health", tags=["system"])
def health():
    """Health check used by Render and other orchestrators."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:  # database unreachable
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from exc

    return {
        "status": "ok",
        "environment": ENVIRONMENT,
        "database": engine.dialect.name,
        "max_upload_mb": MAX_UPLOAD_MB,
    }
