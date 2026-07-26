"""
app.py
Streamlit entry point. Shows the login page until a user is authenticated,
then routes to a role-labeled home screen, Clients, Projects, Tasks,
Documents, or Client Dashboard page.
"""

import pandas as pd
import streamlit as st

from login import render_login
from api_client import (
    get_clients, create_client, update_client, delete_client,
    get_tasks, create_task, patch_task_status, delete_task,
    list_documents, upload_document, download_document, delete_document,
    get_users,
    get_projects, create_project, update_project, assign_team,
    get_client_dashboard,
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
            password = st.text_input("Client login password (optional)", type="password")
            submitted = st.form_submit_button("Add client")
            if submitted:
                payload = {
                    "company_name": company_name,
                    "contact_name": contact_name or None,
                    "email": email or None,
                    "phone": phone or None,
                    "status": status,
                    "password": password or None,
                }
                resp = create_client(token, payload)
                if resp.status_code in {200, 201}:
                    st.success("Client created.")
                    if password:
                        st.info(f"Client login ban gaya — email: {email}")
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


def render_projects_page():
    st.title("Projects")
    user = st.session_state.get("user")
    token = st.session_state.get("access_token")
    role = user.get("role") if user else None

    if role not in {"admin", "manager"}:
        st.warning("You do not have access to the Projects page.")
        return

    projects_resp = get_projects(token)
    if projects_resp.status_code != 200:
        show_api_error(projects_resp)
        return

    projects = projects_resp.json()

    if not projects:
        st.info("No projects found.")
        return

    df = pd.DataFrame(projects)
    st.subheader("Project list")
    st.dataframe(
        df[["name", "client_id", "status", "deadline", "budget"]],
        use_container_width=True,
        hide_index=True,
    )

    if role in {"admin", "manager"}:
        st.subheader("Create project")

        clients_resp = get_clients(token)
        client_options = {}
        if clients_resp.status_code == 200:
            for c in clients_resp.json():
                client_options[c["company_name"]] = c["id"]
        else:
            show_api_error(clients_resp)

        with st.form("create_project_form", clear_on_submit=True):
            client_name = st.selectbox("Client", list(client_options.keys()))
            name = st.text_input("Project name")
            description = st.text_area("Description")
            budget = st.number_input("Budget", min_value=0.0, step=100.0)
            deadline = st.date_input("Deadline")
            status = st.selectbox("Status", ["planning", "active", "on_hold", "completed"])

            submitted = st.form_submit_button("Create project")
            if submitted:
                payload = {
                    "client_id": client_options[client_name],
                    "name": name,
                    "description": description,
                    "budget": float(budget),
                    "deadline": str(deadline),
                    "status": status,
                }
                resp = create_project(token, payload)
                if resp.status_code in {200, 201}:
                    st.success("Project created.")
                    st.rerun()
                else:
                    show_api_error(resp)

        st.subheader("Assign team members")
        users_resp = get_users(token)
        user_lookup = {}
        if users_resp.status_code == 200:
            for u in users_resp.json():
                user_lookup[f"{u['email']} ({u['role']})"] = u["id"]
        else:
            st.warning("Could not load users list for assignment.")

        project_select = st.selectbox("Project", [p["name"] for p in projects])
        selected_project = next((p for p in projects if p["name"] == project_select), None)
        if selected_project is not None:
            selected_members = st.multiselect(
                "Project team",
                list(user_lookup.keys()),
                default=[],
            )
            if st.button("Save team members"):
                user_ids = [user_lookup[label] for label in selected_members]
                resp = assign_team(token, str(selected_project["id"]), user_ids)
                if resp.status_code in {200, 201}:
                    st.success("Project team updated.")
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

        users_resp = get_users(token)
        user_options = {"Unassigned": None}
        if users_resp.status_code == 200:
            for u in users_resp.json():
                user_options[f"{u['name']} ({u['email']})"] = u["id"]
        else:
            st.warning("Could not load users list for assignment.")

        with st.form("create_task_form", clear_on_submit=True):
            title = st.text_input("Title")
            description = st.text_area("Description")
            status = st.selectbox("Status", ["todo", "in_progress", "testing", "done"])
            assignee_label = st.selectbox("Assign to", list(user_options.keys()))
            submitted = st.form_submit_button("Create task")
            if submitted:
                payload = {
                    "title": title,
                    "description": description,
                    "status": status,
                    "assigned_to": user_options[assignee_label],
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

    # Projects list laao — upload dropdown ke liye
    projects_resp = get_projects(token)
    project_lookup = {"General (not linked to a project)": None}
    if projects_resp.status_code == 200:
        for p in projects_resp.json():
            project_lookup[p["name"]] = p["id"]

    st.subheader("Upload document")
    with st.form("upload_document_form", clear_on_submit=True):
        project_label = st.selectbox("Link to project", list(project_lookup.keys()))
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
                selected_project_id = project_lookup[project_label]
                resp = upload_document(
                    token, uploaded,
                    project_id=str(selected_project_id) if selected_project_id else None,
                )
                if resp.status_code in (200, 201):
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

    # project_id -> project name mapping (reverse lookup)
    project_id_to_name = {str(v): k for k, v in project_lookup.items() if v is not None}

    # Documents ko project ke hisaab se group karo
    grouped_docs = {}
    for doc in documents:
        pid = doc.get("project_id")
        group_name = project_id_to_name.get(str(pid), "General (not linked to a project)") if pid else "General (not linked to a project)"
        grouped_docs.setdefault(group_name, []).append(doc)

    for group_name, docs_in_group in grouped_docs.items():
        st.subheader(group_name)
        for doc in docs_in_group:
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
        st.divider()


@st.dialog("Document Preview", width="large")
def show_document_preview(token, doc):
    view_resp = download_document(token, str(doc["id"]))
    if view_resp.status_code == 200:
        filename_lower = doc["filename"].lower()
        if filename_lower.endswith((".png", ".jpg", ".jpeg", ".gif")):
            st.image(view_resp.content)
        elif filename_lower.endswith(".pdf"):
            import base64
            b64 = base64.b64encode(view_resp.content).decode()
            st.markdown(
                f'<iframe src="data:application/pdf;base64,{b64}" width="100%" height="500"></iframe>',
                unsafe_allow_html=True,
            )
        elif filename_lower.endswith((".txt", ".csv", ".md")):
            st.text(view_resp.content.decode(errors="replace"))
        elif filename_lower.endswith(".docx"):
            import mammoth
            import io
            result = mammoth.convert_to_html(io.BytesIO(view_resp.content))
            styled_html = f"""
            <div style="background-color: white; color: black; padding: 20px; font-family: Arial, sans-serif; line-height: 1.6;">
                {result.value}
            </div>
            """
            st.components.v1.html(styled_html, height=500, scrolling=True)
        else:
            st.info("Preview not supported for this file type — please download instead.")
    else:
        show_api_error(view_resp)


def render_client_dashboard_page():
    st.title("Client Dashboard")
    token = st.session_state.get("access_token")
    dashboard_resp = get_client_dashboard(token)
    if dashboard_resp.status_code != 200:
        show_api_error(dashboard_resp)
        return

    dashboards = dashboard_resp.json()

    if not dashboards:
        st.info("No projects found for your account yet.")
        return

    for dashboard in dashboards:
        st.subheader(dashboard["project_name"])
        st.progress(dashboard["progress_percent"] / 100)
        st.write(f"Progress: {dashboard['progress_percent']}%")

        col1, col2 = st.columns(2)
        with col1:
            st.write(f"Status: {dashboard['status']}")
        with col2:
            st.write(f"Deadline: {dashboard['deadline']}")

        st.write(dashboard["milestone_info"])

        st.write("**Documents**")
        if not dashboard["documents"]:
            st.info("No project documents found.")
        else:
            for doc in dashboard["documents"]:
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
                            key=f"client_download_{doc['id']}",
                        )
                    else:
                        show_api_error(resp)
                with col3:
                    if st.button("View", key=f"client_view_{doc['id']}"):
                        show_document_preview(token, doc)

        st.divider()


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

        if role == "client":
            pages = ["Client Dashboard"]
        else:
            pages = ["Home", "Tasks", "Documents"]
            if role in {"admin", "manager"}:
                pages.insert(1, "Clients")
                pages.insert(2, "Projects")
        page = st.radio("Go to", pages)

    if page == "Home":
        render_home_page()
    elif page == "Clients":
        render_clients_page()
    elif page == "Projects":
        render_projects_page()
    elif page == "Tasks":
        render_tasks_page()
    elif page == "Documents":
        render_documents_page()
    elif page == "Client Dashboard":
        render_client_dashboard_page()


if __name__ == "__main__":
    main()