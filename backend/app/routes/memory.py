from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Memory, User
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/api/memory", tags=["memory"])


class MemoryIn(BaseModel):
    content: str
    kind: str = "preference"
    approved: bool = True


def to_dict(m: Memory):
    return {
        "id": m.id,
        "content": m.content,
        "kind": m.kind,
        "approved": m.approved,
        "created_at": m.created_at
    }


@router.post("")
def add(
    body: MemoryIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    m = Memory(
        user_id=user.id,
        content=body.content,
        kind=body.kind,
        approved=body.approved
    )

    db.add(m)
    db.commit()
    db.refresh(m)

    return to_dict(m)


@router.get("")
def list_all(
    q: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    query = db.query(Memory).filter(Memory.user_id == user.id)

    if q:
        query = query.filter(Memory.content.ilike(f"%{q}%"))

    return [
        to_dict(m)
        for m in query.order_by(Memory.id.desc()).all()
    ]


@router.patch("/{memory_id}/approve")
def approve(
    memory_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    m = db.query(Memory).filter(
        Memory.id == memory_id,
        Memory.user_id == user.id
    ).first()

    if not m:
        raise HTTPException(404, "Memory not found")

    m.approved = True
    db.commit()
    db.refresh(m)

    return to_dict(m)


@router.delete("/{memory_id}")
def delete(
    memory_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    m = db.query(Memory).filter(
        Memory.id == memory_id,
        Memory.user_id == user.id
    ).first()

    if m:
        db.delete(m)
        db.commit()

    return {"ok": True}