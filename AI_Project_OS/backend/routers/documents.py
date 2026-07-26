from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4
import re

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_user, require_role
import models
import schemas

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_ROOT = Path(__file__).resolve().parent.parent / "uploaded_files"
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)


def safe_filename(name: str) -> str:
    name = name or "upload"
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def serialize_document(document: models.Document) -> schemas.DocumentOut:
    return schemas.DocumentOut(
        id=document.id,
        organization_id=document.organization_id,
        project_id=document.project_id,
        filename=document.filename,
        uploaded_by=document.uploaded_by,
        uploaded_at=document.uploaded_at,
    )


@router.post("/upload", response_model=schemas.DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    project_id: Optional[UUID] = Form(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Agar project_id diya gaya hai, confirm karo wo project isi organization ka hai
    if project_id is not None:
        project = (
            db.query(models.Project)
            .filter(
                models.Project.id == project_id,
                models.Project.organization_id == current_user.organization_id,
            )
            .first()
        )
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

    clean_name = safe_filename(file.filename)
    unique_name = f"{uuid4()}_{clean_name}"
    storage_path = UPLOAD_ROOT / unique_name

    file_bytes = file.file.read()
    storage_path.write_bytes(file_bytes)

    document = models.Document(
        organization_id=current_user.organization_id,
        project_id=project_id,
        filename=clean_name,
        storage_path=str(storage_path),
        uploaded_by=current_user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return serialize_document(document)


@router.get("", response_model=list[schemas.DocumentOut])
def list_documents(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    documents = (
        db.query(models.Document)
        .filter(models.Document.organization_id == current_user.organization_id)
        .all()
    )
    return [serialize_document(doc) for doc in documents]


@router.get("/{document_id}/download")
def download_document(
    document_id: UUID,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = (
        db.query(models.Document)
        .filter(
            models.Document.id == document_id,
            models.Document.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return FileResponse(
        path=document.storage_path,
        filename=document.filename,
        media_type="application/octet-stream",
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    _: None = Depends(require_role(["admin", "manager"])),
):
    document = (
        db.query(models.Document)
        .filter(
            models.Document.id == document_id,
            models.Document.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        Path(document.storage_path).unlink(missing_ok=True)
    except Exception:
        pass

    db.delete(document)
    db.commit()
    return None