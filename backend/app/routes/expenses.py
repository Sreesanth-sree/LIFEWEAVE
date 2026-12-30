from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import Expense, User
from app.auth.dependencies import get_current_user
from app.ai.expense_categorizer import categorize

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


class ExpenseIn(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    amount: float = Field(gt=0, allow_inf_nan=False)
    category: Optional[str] = Field(default=None, max_length=60)
    spent_on: Optional[date] = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


def to_dict(e: Expense):
    return {
        "id": e.id,
        "title": e.title,
        "amount": e.amount,
        "category": e.category,
        "spent_on": e.spent_on
    }


@router.post("")
def add_expense(
    body: ExpenseIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    e = Expense(
        user_id=user.id,
        title=body.title,
        amount=body.amount,
        category=body.category or categorize(body.title),
        spent_on=body.spent_on or date.today()
    )

    db.add(e)
    db.commit()
    db.refresh(e)

    return to_dict(e)


@router.get("")
def list_expenses(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    rows = db.query(Expense).filter(
        Expense.user_id == user.id
    ).order_by(Expense.spent_on.desc(), Expense.id.desc()).all()

    return [to_dict(e) for e in rows]


@router.delete("/{expense_id}")
def delete(
    expense_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    e = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == user.id
    ).first()

    if e:
        db.delete(e)
        db.commit()

    return {"ok": True}


@router.get("/summary")
def summary(
    month: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    month = month or date.today().strftime("%Y-%m")

    try:
        start = date.fromisoformat(month + "-01")
    except ValueError:
        raise HTTPException(400, "Month must use YYYY-MM format")

    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)

    rows = db.query(Expense).filter(
        Expense.user_id == user.id,
        Expense.spent_on >= start,
        Expense.spent_on < end
    ).all()

    by_cat = {}

    for e in rows:
        by_cat[e.category] = by_cat.get(e.category, 0) + e.amount

    return {
        "month": month,
        "total": round(sum(by_cat.values()), 2),
        "by_category": [
            {"category": k, "amount": round(v, 2)}
            for k, v in sorted(by_cat.items(), key=lambda x: -x[1])
        ]
    }
