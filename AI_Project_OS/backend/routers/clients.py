"""
routers/clients.py
Module 2 — Client Management.
This file is the pattern to copy for every future module
(projects.py, tasks.py, documents.py): a router, protected by
require_role(...), that always filters by the current user's
organization_id — never returns another organization's data.
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_role, get_current_user
import models
import schemas

router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=list[schemas.ClientOut])
def list_clients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "manager"])),
):
    return (
        db.query(models.Client)
        .filter(models.Client.organization_id == current_user.organization_id)
        .all()
    )


@router.post("", response_model=schemas.ClientOut)
def create_client(
    payload: schemas.ClientCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    client = models.Client(
        organization_id=current_user.organization_id,
        **payload.model_dump(),
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@router.get("/{client_id}", response_model=schemas.ClientOut)
def get_client(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    client = (
        db.query(models.Client)
        .filter(models.Client.id == client_id, models.Client.organization_id == current_user.organization_id)
        .first()
    )
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    return client


@router.put("/{client_id}", response_model=schemas.ClientOut)
def update_client(
    client_id: uuid.UUID,
    payload: schemas.ClientUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    client = (
        db.query(models.Client)
        .filter(models.Client.id == client_id, models.Client.organization_id == current_user.organization_id)
        .first()
    )
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(client, field, value)

    db.commit()
    db.refresh(client)
    return client


@router.delete("/{client_id}")
def delete_client(
    client_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    client = (
        db.query(models.Client)
        .filter(models.Client.id == client_id, models.Client.organization_id == current_user.organization_id)
        .first()
    )
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    db.delete(client)
    db.commit()
    return {"detail": "Client deleted."}