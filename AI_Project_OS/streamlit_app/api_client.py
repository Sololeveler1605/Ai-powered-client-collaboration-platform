"""
api_client.py
Every Streamlit page calls the backend through these functions instead of
using `requests` directly everywhere — keeps the base URL and auth header
handling in one place.
"""

import os
from typing import Optional

import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def login(email: str, password: str):
    """Returns (data, error). data has access_token + user on success."""
    response = requests.post(
        f"{API_BASE_URL}/auth/login",
        data={"username": email, "password": password},  # OAuth2 form fields
    )
    if response.status_code != 200:
        return None, response.json().get("detail", "Login failed.")
    return response.json(), None


def api_request(
    method: str,
    path: str,
    *,
    token: Optional[str] = None,
    json_body: Optional[dict] = None,
    files: Optional[dict] = None,
):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request_kwargs = {"headers": headers, "timeout": 30}
    if files is not None:
        request_kwargs["files"] = files
    else:
        request_kwargs["json"] = json_body or {}
    return requests.request(
        method=method.upper(),
        url=f"{API_BASE_URL}{path}",
        **request_kwargs,
    )


# ---------- Clients ----------
def get_clients(token: str):
    return api_request("GET", "/clients", token=token)


def create_client(token: str, payload: dict):
    return api_request("POST", "/clients", token=token, json_body=payload)


def update_client(token: str, client_id: str, payload: dict):
    return api_request("PUT", f"/clients/{client_id}", token=token, json_body=payload)


def delete_client(token: str, client_id: str):
    return api_request("DELETE", f"/clients/{client_id}", token=token)


# ---------- Tasks ----------
def get_tasks(token: str):
    return api_request("GET", "/tasks", token=token)


def create_task(token: str, payload: dict):
    return api_request("POST", "/tasks", token=token, json_body=payload)


def patch_task_status(token: str, task_id: str, payload: dict):
    return api_request("PATCH", f"/tasks/{task_id}/status", token=token, json_body=payload)


def delete_task(token: str, task_id: str):
    return api_request("DELETE", f"/tasks/{task_id}", token=token)


# ---------- Documents ----------
def list_documents(token: str):
    return api_request("GET", "/documents", token=token)


def upload_document(token: str, file):
    return api_request(
        "POST", "/documents/upload", token=token,
        files={"file": (file.name, file.getvalue(), file.type)},
    )


def download_document(token: str, document_id: str):
    return api_request("GET", f"/documents/{document_id}/download", token=token)


def delete_document(token: str, document_id: str):
    return api_request("DELETE", f"/documents/{document_id}", token=token)