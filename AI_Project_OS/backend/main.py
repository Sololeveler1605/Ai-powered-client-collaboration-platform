"""
main.py
FastAPI application entry point. Run with:
    uvicorn main:app --reload
Then open http://localhost:8000/docs to test every endpoint interactively.
"""

from asyncio import tasks

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from streamlit import App

from database import Base, engine
from routers.auth import router as auth_router
from routers.clients import router as clients_router
from routers.tasks import router as tasks_router
from routers import auth, clients
from routers.documents import router as documents_router
from routers.users import router as users_router

from routers.projects import router as projects_router
from routers.client_dashboard import router as client_dashboard_router


app = FastAPI(title="AI Project OS API", version="0.1.0")

app.include_router(users_router)


app.include_router(projects_router)
app.include_router(client_dashboard_router)

# Allows the Streamlit app (running on a different port) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your real Streamlit URL before production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(clients_router)

app.include_router(tasks_router)
app.include_router(documents_router)

# As you build more modules, add one line each here:
# from routers import projects, tasks, documents
# app.include_router(projects.router)
# app.include_router(tasks.router)
# app.include_router(documents.router)


@app.get("/")
def health_check():
    return {"status": "ok", "message": "AI Project OS API is running."}