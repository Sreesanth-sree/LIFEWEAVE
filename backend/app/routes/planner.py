from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Task, User
from app.auth.dependencies import get_current_user
from app.ai.planner import build_schedule, priority_score

router = APIRouter(prefix="/api/planner", tags=["planner"])


class TaskIn(BaseModel):
    title: str
    deadline: Optional[datetime] = None
    priority: int = Field(default=2, ge=1, le=3)
    duration_min: int = Field(default=30, gt=0)


def to_dict(t: Task):
    return {
        "id": t.id,
        "title": t.title,
        "deadline": t.deadline,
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
    now = datetime.now()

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