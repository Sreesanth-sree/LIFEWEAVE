import os

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_BYTES, MAX_UPLOAD_MB
from app.database.db import get_db
from app.models.models import Document, User
from app.auth.dependencies import get_current_user
from app.services.extract import extract_text
from app.ai.summarizer import summarize, explain

router = APIRouter(prefix="/api/documents", tags=["documents"])

ALLOWED_EXTENSIONS = (
    ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".txt", ".md",
)


@router.post("/upload")
async def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    raw_name = (file.filename or "upload").replace("\\", "/")
    filename = os.path.basename(raw_name).strip() or "upload"

    # Keep the extension and fit the database column (VARCHAR(300)).
    stem, ext = os.path.splitext(filename)
    if len(filename) > 255:
        filename = stem[: 255 - len(ext)] + ext

    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            415,
            "Unsupported file type. Allowed: PDF, PNG, JPG, WEBP, BMP, TXT, MD.",
        )

    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(
            413,
            f"File is too large. Maximum size is {MAX_UPLOAD_MB} MB.",
        )

    data = await file.read()

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            413,
            f"File is too large. Maximum size is {MAX_UPLOAD_MB} MB.",
        )

    if not data:
        raise HTTPException(422, "The uploaded file is empty.")

    try:
        text = extract_text(filename, data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    if not text:
        raise HTTPException(422, "No text could be extracted from this file.")

    doc = Document(
        user_id=user.id,
        filename=filename,
        text=text,
        summary=summarize(text),
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    return {
        "id": doc.id,
        "filename": doc.filename,
        "summary": doc.summary,
        "key_terms": explain(text),
        "characters": len(text),
    }


@router.get("")
def list_docs(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    docs = db.query(Document).filter(
        Document.user_id == user.id
    ).order_by(Document.id.desc()).all()

    return [
        {
            "id": d.id,
            "filename": d.filename,
            "summary": d.summary,
            "created_at": d.created_at,
        }
        for d in docs
    ]


@router.get("/{doc_id}")
def get_doc(
    doc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    d = db.query(Document).filter(
        Document.id == doc_id,
        Document.user_id == user.id,
    ).first()

    if not d:
        raise HTTPException(404, "Document not found")

    return {
        "id": d.id,
        "filename": d.filename,
        "text": d.text,
        "summary": d.summary,
        "key_terms": explain(d.text),
    }


@router.delete("/{doc_id}")
def delete(
    doc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    d = db.query(Document).filter(
        Document.id == doc_id,
        Document.user_id == user.id,
    ).first()

    if d:
        db.delete(d)
        db.commit()

    return {"ok": True}
