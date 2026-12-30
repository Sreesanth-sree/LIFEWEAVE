from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.models import User
from app.auth.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["authentication"])


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 2:
            raise ValueError("Name must contain at least 2 characters")

        return value

    @field_validator("password")
    @classmethod
    def password_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be blank")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = str(body.email).strip().lower()

    existing = db.query(User).filter(User.email == email).first()

    if existing:
        raise HTTPException(409, "Email already registered")

    user = User(
        name=body.name,
        email=email,
        password_hash=hash_password(body.password)
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError as exc:
        # Handles two simultaneous registrations for the same email.
        db.rollback()
        raise HTTPException(409, "Email already registered") from exc

    db.refresh(user)

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = str(body.email).strip().lower()

    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email
    }
