from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS, ENVIRONMENT, MAX_UPLOAD_MB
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
    return {
        "status": "ok",
        "environment": ENVIRONMENT,
        "max_upload_mb": MAX_UPLOAD_MB,
    }
