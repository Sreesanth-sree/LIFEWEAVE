from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.db import Base, engine
from app.models import models
from app.routes import (
    auth,
    assistant,
    documents,
    planner,
    memory,
    expenses
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="LIFEWEAVE API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (
    auth,
    assistant,
    documents,
    planner,
    memory,
    expenses
):
    app.include_router(r.router)


@app.get("/")
def root():
    return {"app": "LIFEWEAVE", "status": "running"}