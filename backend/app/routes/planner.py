from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Task, User, utcnow
from app.auth.dependencies import get_current_user
from app.ai.planner import build_schedule, priority_score

router = APIRouter(prefix="/api/planner", tags=["planner"])


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    deadline: Optional[datetime] = None
    priority: int = Field(default=2, ge=1, le=3)
    duration_min: int = Field(default=30, gt=0, le=1440)

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value

    @field_validator("deadline")
    @classmethod
    def normalize_deadline(cls, value: Optional[datetime]) -> Optional[datetime]:
        # Deadlines are stored as naive UTC timestamps for SQLite/PostgreSQL
        # compatibility. Timezone-aware input (e.g. ISO strings ending in Z)
        # is converted to UTC; naive input is treated as UTC.
        if value is not None and value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


def _utc_iso(value: Optional[datetime]) -> Optional[str]:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def to_dict(t: Task):
    return {
        "id": t.id,
        "title": t.title,
        "deadline": _utc_iso(t.deadline),
        "priority": t.priority,
        "duration_min": t.duration_min,
        "done": t.done
    }


@router.post("/tasks")
def add_task(
    body: TaskIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    t = Task(user_id=user.id, **body.model_dump())

    db.add(t)
    db.commit()
    db.refresh(t)

    return to_dict(t)


@router.get("/tasks")
def list_tasks(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    now = utcnow()

    tasks = db.query(Task).filter(
        Task.user_id == user.id
    ).all()

    tasks.sort(key=lambda t: (t.done, -priority_score(t, now)))

    return [to_dict(t) for t in tasks]


@router.patch("/tasks/{task_id}/toggle")
def toggle(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    t = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user.id
    ).first()

    if not t:
        raise HTTPException(404, "Task not found")

    t.done = not t.done
    db.commit()
    db.refresh(t)

    return to_dict(t)


@router.delete("/tasks/{task_id}")
def delete(
    task_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    t = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == user.id
    ).first()

    if t:
        db.delete(t)
        db.commit()

    return {"ok": True}


@router.get("/schedule")
def schedule(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    tasks = db.query(Task).filter(
        Task.user_id == user.id
    ).all()

    return build_schedule(tasks)
