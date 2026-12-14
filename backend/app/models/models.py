from datetime import datetime, date, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    Date,
    Text,
    ForeignKey,
)

from app.database.db import Base


def utcnow() -> datetime:
    """Naive UTC timestamp (kept naive for SQLite/PostgreSQL compatibility)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(300), nullable=False)
    deadline = Column(DateTime, nullable=True)
    priority = Column(Integer, default=2)
    duration_min = Column(Integer, default=30)
    done = Column(Boolean, default=False)


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    title = Column(String(300), nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(String(60), default="Other")
    spent_on = Column(Date, default=date.today)


class Memory(Base):
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    kind = Column(String(30), default="preference")
    approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    filename = Column(String(300))
    text = Column(Text)
    summary = Column(Text)
    created_at = Column(DateTime, default=utcnow)
