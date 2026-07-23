"""
app.py
Streamlit entry point. Shows the login page until a user is authenticated,
then routes to a role-labeled home screen, Clients, Tasks, or Documents page.
"""

import pandas as pd
import streamlit as st

from login import render_login
from api_client import (
    get_clients, create_client, update_client, delete_client,
    get_tasks, create_task, patch_task_status, delete_task,
    list_documents, upload_document, download_document, delete_document,
)

st.set_page_config(page_title="AI Project OS", layout="wide")


def show_api_error(response):
    try:
        payload = response.json()
        detail = payload.get("detail", payload)
    except Exception:
        detail = response.text

    if response.status_code == 403:
        st.error(f"Forbidden: {detail}")
    elif response.status_code == 404:
        st.error(f"Not found: {detail}")
    else:
        st.error(f"Request failed ({response.status_code}): {detail}")


def render_home_page():
    user = st.session_state["user"]
    role = user["role"]
    st.title(f"{role.capitalize()} Home")
    st.write(f"Welcome, {user['name']}! This is your empty {role} home screen.")


def render_clients_page():
    st.title("Clients")
    user = st.session_state.get("user")
    token = st.session_state.get("access_token")
    role = user.get("role") if user else None

    if role not in {"admin", "manager"}:
        st.warning("You do not have access to the Clients page.")
        return

    clients_resp = get_clients(token)
    if clients_resp.status_code != 200:
        show_api_error(clients_resp)
        return

    clients = clients_resp.json()
    if not clients:
        st.info("No clients found for your organization.")
        return

    df = pd.DataFrame(clients)
    st.subheader("Client list")
    st.dataframe(
        df[["company_name", "contact_name", "email", "phone", "status"]],
        use_container_width=True,
        hide_index=True,
    )

    if role == "admin":
        st.subheader("Add client")
        with st.form("add_client_form", clear_on_submit=True):
            company_name = st.text_input("Company name")
            contact_name = st.text_input("Contact name")
            email = st.text_input("Email")
            phone = st.text_input("Phone")
            status = st.selectbox("Status", ["active", "pending", "inactive"])
            submitted = st.form_submit_button("Add client")
            if submitted:
                payload = {
                    "company_name": company_name,
                    "contact_name": contact_name,
                    "email": email,
                    "phone": phone,
                    "status": status,
                }
                resp = create_client(token, payload)
                if resp.status_code in {200, 201}:
                    st.success("Client created.")
                    st.rerun()
                else:
                    show_api_error(resp)

        st.subheader("Edit client")
        client_options = {f"{c['company_name']} ({c['id']})": c for c in clients}
        selected_label = st.selectbox("Select client to edit", list(client_options.keys()))
        selected_client = client_options[selected_label]

        with st.form("edit_client_form"):
            company_name = st.text_input("Company name", value=selected_client["company_name"])
            contact_name = st.text_input("Contact name", value=selected_client["contact_name"])
            email = st.text_input("Email", value=selected_client["email"])
            phone = st.text_input("Phone", value=selected_client["phone"])
            status = st.selectbox(
                "Status", ["active", "pending", "inactive"],
                index=["active", "pending", "inactive"].index(selected_client["status"]),
            )
            submitted = st.form_submit_button("Update client")
            if submitted:
                payload = {
                    "company_name": company_name,
                    "contact_name": contact_name,
                    "email": email,
                    "phone": phone,
                    "status": status,
                }
                resp = update_client(token, selected_client["id"], payload)
                if resp.status_code == 200:
                    st.success("Client updated.")
                    st.rerun()
                else:
                    show_api_error(resp)

        st.subheader("Delete client")
        delete_client_id = st.selectbox("Select client to delete", [c["id"] for c in clients])
        confirm_delete = st.checkbox("I confirm deletion")
        if confirm_delete and st.button("Delete client", type="primary"):
            resp = delete_client(token, delete_client_id)
            if resp.status_code == 200:
                st.success("Client deleted.")
                st.rerun()
            else:
                show_api_error(resp)


def render_tasks_page():
    st.title("Tasks")
    user = st.session_state.get("user")
    token = st.session_state.get("access_token")
    role = user.get("role") if user else None

    tasks_resp = get_tasks(token)
    if tasks_resp.status_code != 200:
        show_api_error(tasks_resp)
        return

    tasks = tasks_resp.json()
    if not tasks:
        st.info("No tasks found for your organization.")
        return

    status_order = {
        "todo": "To do",
        "in_progress": "In progress",
        "testing": "Testing",
        "done": "Done",
    }

    status_columns = st.columns(4)
    grouped = {key: [] for key in status_order}
    for task in tasks:
        grouped[task["status"]].append(task)

    for idx, (status_key, status_label) in enumerate(status_order.items()):
        with status_columns[idx]:
            st.subheader(status_label)
            for task in grouped[status_key]:
                assignee_name = task.get("assigned_to") or "Unassigned"
                st.markdown(f"### {task['title']}")
                st.caption(f"Assignee: {assignee_name}")
                if status_key != "done":
                    next_status = list(status_order.keys())[list(status_order.keys()).index(status_key) + 1]
                    if st.button(f"Move to {status_order[next_status]}", key=f"move_{task['id']}"):
                        payload = {"status": next_status}
                        resp = patch_task_status(token, str(task["id"]), payload)
                        if resp.status_code == 200:
                            st.success("Task status updated.")
                            st.rerun()
                        else:
                            show_api_error(resp)

    if role in {"admin", "manager"}:
        st.subheader("Create task")
        with st.form("create_task_form", clear_on_submit=True):
            title = st.text_input("Title")
            description = st.text_area("Description")
            status = st.selectbox("Status", ["todo", "in_progress", "testing", "done"])
            submitted = st.form_submit_button("Create task")
            if submitted:
                payload = {
                    "title": title,
                    "description": description,
                    "status": status,
                    "assigned_to": None,
                }
                resp = create_task(token, payload)
                if resp.status_code in {200, 201}:
                    st.success("Task created.")
                    st.rerun()
                else:
                    show_api_error(resp)


def render_documents_page():
    st.title("Documents")
    user = st.session_state.get("user")
    token = st.session_state.get("access_token")
    role = user.get("role") if user else None

    if "doc_uploader_key" not in st.session_state:
        st.session_state["doc_uploader_key"] = 0

    st.subheader("Upload document")
    with st.form("upload_document_form", clear_on_submit=True):
        uploaded = st.file_uploader(
            "Choose a file",
            type=None,
            key=f"doc_uploader_{st.session_state['doc_uploader_key']}"
        )
        submit = st.form_submit_button("Upload")
        if submit:
            if uploaded is None:
                st.warning("Please choose a file first.")
            else:
                resp = upload_document(token, uploaded)
                if resp.status_code in (200, 201):
                     st.session_state["doc_uploader_key"] += 1
                     st.success("Document uploaded.")
                     st.rerun()
                else:
                    show_api_error(resp)
        

    if uploaded is not None:
        if st.button("Confirm upload"):
            resp = upload_document(token, uploaded)
            if resp.status_code in {200, 201}:
                st.session_state["doc_uploader_key"] += 1
                st.success("Document uploaded.")
                st.rerun()
            else:
                show_api_error(resp)

    documents_resp = list_documents(token)
    if documents_resp.status_code != 200:
        show_api_error(documents_resp)
        return

    documents = documents_resp.json()
    if not documents:
        st.info("No documents found for your organization.")
        return

    for doc in documents:
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.write(doc["filename"])
        with col2:
            resp = download_document(token, str(doc["id"]))
            if resp.status_code == 200:
                st.download_button(
                    label="Download",
                    data=resp.content,
                    file_name=doc["filename"],
                    mime="application/octet-stream",
                    key=f"download_{doc['id']}",
                )
            else:
                show_api_error(resp)
        with col3:
            if role in {"admin", "manager"}:
                if st.button("Delete", key=f"delete_doc_{doc['id']}"):
                    delete_resp = delete_document(token, str(doc["id"]))
                    if delete_resp.status_code == 204:
                        st.success("Document deleted.")
                        st.rerun()
                    else:
                        show_api_error(delete_resp)

def main():
    if "access_token" not in st.session_state:
        render_login()
        return

    user = st.session_state["user"]
    role = user["role"]

    with st.sidebar:
        st.write(f"**{user['name']}**")
        st.write(f"Role: `{role}`")
        if st.button("Log out"):
            st.session_state.clear()
            st.rerun()

        st.subheader("Navigation")
        pages = ["Home", "Tasks", "Documents"]
        if role in {"admin", "manager"}:
            pages.insert(1, "Clients")
        page = st.radio("Go to", pages)

    if page == "Home":
        render_home_page()
    elif page == "Clients":
        render_clients_page()
    elif page == "Tasks":
        render_tasks_page()
    elif page == "Documents":
        render_documents_page()


if __name__ == "__main__":
    main()