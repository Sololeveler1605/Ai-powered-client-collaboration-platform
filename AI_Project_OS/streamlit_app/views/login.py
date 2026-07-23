"""
views/login.py
Real login screen — calls POST /auth/login and stores the JWT + user info
in st.session_state, which every other page then reads to know who's
logged in and what role they have.
"""

import streamlit as st
from api_client import login

st.set_page_config(page_title="AI Project OS — Login", page_icon="🔺")

st.title("AI Project OS")
st.caption("Sign in to continue")

with st.form("login_form"):
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")
    submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)

    if submitted:
        result = login(email, password)
        if result:
            st.session_state["access_token"] = result["access_token"]
            st.session_state["user"] = result["user"]
            st.success(f"Welcome, {result['user']['name']} ({result['user']['role']})")
            st.rerun()
        else:
            st.error("Incorrect email or password.")

if "user" in st.session_state:
    st.info(f"Logged in as {st.session_state['user']['email']} — role: {st.session_state['user']['role']}")
    st.caption("Wire this up to app.py's st.navigation so login gates access to the role dashboards.")