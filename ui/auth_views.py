"""Role selection, student signup/login and admin login."""
import streamlit as st

from src import auth
from ui.neo import brand
from ui.theme import card, go


def role_page() -> None:
    st.title("Welcome to GradUP!")
    st.subheader("Choose your role")
    left, right = st.columns(2)
    with left:
        card("Student", "Build your profile, predict your grade and track progress.", "🎓")
        if st.button("Continue as student", type="primary"):
            go("student_auth")
    with right:
        card("Admin", "Monitor students, analytics and reports.", "🛡️")
        if st.button("Continue as admin", key="admin_role"):
            go("admin_auth")


def student_auth_page() -> None:
    brand()
    if st.session_state.get("auth_mode") == "signup":
        st.subheader("Create your account")
        with st.form("signup"):
            name = st.text_input("Full name")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password (8+ characters)", type="password",
                                     key="signup_password")
            confirm = st.text_input("Confirm password", type="password")
            if st.form_submit_button("Create account", type="primary"):
                _enter(lambda: auth.signup(name, email, password, confirm))
        st.write("Already have an account?")
        _switch("Login", "login")
    else:
        st.subheader("Welcome back")
        with st.form("login"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Login", type="primary"):
                _enter(lambda: auth.login(email, password))
        st.write("Coming for the first time?")
        _switch("Sign up", "signup")
    if st.button("Back to role selection"):
        go("role")


def _switch(label: str, mode: str) -> None:
    if st.button(label):
        st.session_state["auth_mode"] = mode
        st.rerun()


def _enter(action) -> None:
    try:
        user = action()
    except auth.AuthError as error:
        st.error(str(error))
        return
    st.session_state.pop("admin", None)
    st.session_state.update(user=user, welcome=True)
    go("dashboard")


def admin_auth_page() -> None:
    if st.button("Back"):
        go("role")
    st.title("Admin login")
    if not _admin_ready():
        st.info("Admin login is not configured. Add it to `.streamlit/secrets.toml`.")
        return
    with st.form("admin_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")
    if submitted:
        try:
            admin = auth.admin_login(username, password)
        except auth.AuthError as error:
            st.error(str(error))
            return
        st.session_state.pop("user", None)
        st.session_state.update(admin=admin, admin_page="dashboard", welcome=True)
        go("admin")


def _admin_ready() -> bool:
    """Read the admin account from Streamlit secrets, if present."""
    try:
        username = st.secrets["ADMIN_USERNAME"]
        password_hash = st.secrets["ADMIN_PASSWORD_HASH"]
    except (KeyError, FileNotFoundError):
        return auth.bootstrap_admin()
    auth.sync_admin(username, password_hash)
    return True
