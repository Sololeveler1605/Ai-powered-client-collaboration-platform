"""
schemas.py
Pydantic models define what a valid API request/response looks like.
These are NOT database tables (that's models.py) — they're the shape of
data going in and out over HTTP.
"""

import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr

from typing import Literal
from datetime import date


# ---------- Auth ----------
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str  # "admin" | "manager" | "employee" | "client"
    organization_id: uuid.UUID


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    role: str
    organization_id: uuid.UUID

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Clients ----------
class ClientCreate(BaseModel):
    company_name: str
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    password: Optional[str] = None   # naya field — client login banane ke liye


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    status: Optional[str] = None


class ClientOut(BaseModel):
    id: uuid.UUID
    company_name: str
    contact_name: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
        


# ---------- Tasks ----------
class TaskCreate(BaseModel):
    project_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    status: Literal["todo", "in_progress", "testing", "done"] = "todo"
    assigned_to: Optional[uuid.UUID] = None


class TaskStatusUpdate(BaseModel):
    status: Literal["todo", "in_progress", "testing", "done"]


class TaskOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    status: str
    assigned_to: Optional[uuid.UUID] = None
    created_by: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Documents ----------
class DocumentOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    filename: str
    uploaded_by: uuid.UUID
    uploaded_at: datetime

    class Config:
        from_attributes = True


class TaskUpdate(BaseModel):
    project_id: Optional[uuid.UUID] = None
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[Literal["todo", "in_progress", "testing", "done"]] = None
    assigned_to: Optional[uuid.UUID] = None
    


# ---------- Projects ----------
class ProjectCreate(BaseModel):
    client_id: uuid.UUID
    name: str
    description: Optional[str] = None
    budget: Optional[float] = None
    deadline: Optional[date] = None
    status: Literal["planning", "active", "on_hold", "completed"] = "planning"


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    budget: Optional[float] = None
    deadline: Optional[date] = None
    status: Optional[Literal["planning", "active", "on_hold", "completed"]] = None


class ProjectTeamUpdate(BaseModel):
    user_ids: list[uuid.UUID]


class ProjectOut(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    client_id: uuid.UUID
    name: str
    description: Optional[str] = None
    budget: Optional[float] = None
    deadline: Optional[date] = None
    status: str
    created_by: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Client Dashboard ----------
class ClientDashboardOut(BaseModel):
    project_id: uuid.UUID
    project_name: str
    status: str
    deadline: Optional[date] = None
    progress_percent: float
    milestone_info: str
    documents: list[DocumentOut]

    class Config:
        from_attributes = True