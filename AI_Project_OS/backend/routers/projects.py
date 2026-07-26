import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_role, get_current_user
import models
import schemas

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=schemas.ProjectOut)
def create_project(
    payload: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "manager"])),
):
    client = (
        db.query(models.Client)
        .filter(
            models.Client.id == payload.client_id,
            models.Client.organization_id == current_user.organization_id,
        )
        .first()
    )
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")

    project = models.Project(
        organization_id=current_user.organization_id,
        client_id=payload.client_id,
        name=payload.name,
        description=payload.description,
        budget=payload.budget,
        deadline=payload.deadline,
        status=payload.status,
        created_by=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[schemas.ProjectOut])
def list_projects(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.Project).filter(
        models.Project.organization_id == current_user.organization_id
    )

    if current_user.role == "manager":
        # Manager sirf apne assigned projects dekhta hai
        query = query.join(
            models.ProjectMember, models.ProjectMember.project_id == models.Project.id
        ).filter(models.ProjectMember.user_id == current_user.id)
    elif current_user.role == "admin":
        pass  # Admin sab dekhta hai
    else:
        raise HTTPException(status_code=403, detail="Not authorized")

    return query.all()


@router.patch("/{project_id}", response_model=schemas.ProjectOut)
def update_project(
    project_id: uuid.UUID,
    payload: schemas.ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "manager"])),
):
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

    for field, value in payload.dict(exclude_unset=True).items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.put("/{project_id}/team", response_model=list[uuid.UUID])
def assign_team(
    project_id: uuid.UUID,
    payload: schemas.ProjectTeamUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "manager"])),
):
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

    # Purane members hata ke naye set karo (simple replace strategy)
    db.query(models.ProjectMember).filter(
        models.ProjectMember.project_id == project_id
    ).delete()

    for user_id in payload.user_ids:
        db.add(models.ProjectMember(project_id=project_id, user_id=user_id))

    db.commit()
    return payload.user_ids


@router.get("/{project_id}/team", response_model=list[schemas.UserOut])
def get_team(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return (
        db.query(models.User)
        .join(models.ProjectMember, models.ProjectMember.user_id == models.User.id)
        .filter(models.ProjectMember.project_id == project_id)
        .all()
    )