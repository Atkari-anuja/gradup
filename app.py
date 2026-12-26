"""GradUP. Run with: streamlit run app.py"""
import streamlit as st

from ui.auth_views import admin_auth_page, role_page, student_auth_page
from ui.admin_views import admin_area
from ui.neo import apply_neo, splash
from ui.student_views import student_area

st.set_page_config(page_title="GradUP", page_icon="🎓", layout="wide",
                   initial_sidebar_state="auto")
apply_neo()

if not st.session_state.get("splash_done"):
    splash()
    st.session_state.update(splash_done=True, page="role")
    st.rerun()

page = st.session_state.get("page", "role")
if "user" in st.session_state:
    student_area()
elif "admin" in st.session_state:
    admin_area()
elif page == "student_auth":
    student_auth_page()
elif page == "admin_auth":
    admin_auth_page()
else:
    role_page()
