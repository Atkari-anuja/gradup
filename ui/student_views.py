"""Student pages: setup, dashboard, graph, tasks, profile and prediction."""
import pandas as pd
import streamlit as st

from src import academics, profiles, tasks
from ui.academic_views import (forecast_history_page, forecast_page, forecast_result_page,
                               subjects_page)
from ui.neo import TAGLINE, brand, splash, tile
from ui.theme import go, logout

NAV = [("🏠 Dashboard", "dashboard"), ("📚 Subjects", "subjects"), ("🚀 Predict", "forecast"),
       ("📈 Graph", "graph"),
       ("✅ Tasks", "tasks"), ("🙂 Profile", "profile")]


def details_form(user_id: int, profile: dict) -> bool:
    """Profile form used for setup and editing. True once saved."""
    with st.form("details"):
        values = {field: st.text_input(label, value=profile.get(field, ""), max_chars=100,
                                       key=f"detail_{field}")
                  for field, label in profiles.TEXT_FIELDS.items()}
        for field, label in profiles.PARENT_FIELDS.items():
            current = profile.get(field)
            values[field] = st.selectbox(
                label, profiles.QUALIFICATIONS, key=f"detail_{field}",
                index=profiles.QUALIFICATIONS.index(current)
                if current in profiles.QUALIFICATIONS else None)
        internet = profile.get("internet")
        values["internet"] = st.selectbox(
            "Internet access", ["yes", "no"],
            index=["yes", "no"].index(internet) if internet else None,
            format_func=str.capitalize)
        submitted = st.form_submit_button("Save profile", type="primary")
    if submitted:
        try:
            profiles.save_details(user_id, **values)
        except ValueError as error:
            st.error(str(error))
            return False
        return True
    return False


def progress_numbers(user_id: int, profile: dict) -> dict:
    """Figures shared by the dashboard and profile, in percentages."""
    records = [r for r in academics.list_forecasts(user_id) if r["overall"]]
    todo = tasks.list_tasks(user_id)
    middles = [sum(r["overall"]["percentage"]) / 2 for r in records]
    latest = middles[-1] if middles else None
    target = profile.get("target_percentage")
    done = sum(t["done"] for t in todo)
    parts = ([min(latest / target, 1.0)] if latest is not None and target else []) + (
        [done / len(todo)] if todo else [])
    return {"records": records, "middles": middles, "latest": latest, "target": target,
            "done": done, "total": len(todo),
            "overall": sum(parts) / len(parts) if parts else 0.0}


def show(value) -> str:
    return "-" if value is None else f"{value:.0f}%"


def dashboard(user: dict, profile: dict) -> None:
    brand()
    numbers = progress_numbers(user["id"], profile)
    st.header(f"Hi, {user['name']} 👋")
    st.text(f"{profile.get('institution', 'School not added')} | "
            f"{profile.get('class_year', 'Class not added')}")
    with st.container(key="cta"):
        if st.button("🚀 Predict My Score", width="stretch"):
            go("forecast")
    st.write("")
    a, b, c, d = st.columns(4)
    with a:
        tile("Latest predicted", show(numbers["latest"]), "middle of range", "pink")
    with b:
        tile("Target", show(numbers["target"]), "this semester", "yellow")
    with c:
        tile("Tasks done", f"{numbers['done']}/{numbers['total']}", "keep ticking", "blue")
    with d:
        tile("Overall progress", f"{numbers['overall']:.0%}", "goal + tasks", "pink")
    st.progress(numbers["overall"])
    st.caption("Overall progress averages your score against target and your completed tasks.")


def tasks_page(user: dict) -> None:
    st.title("✅ My tasks")
    with st.form("add_task", clear_on_submit=True):
        title = st.text_input("New task", max_chars=200)
        if st.form_submit_button("Add task", type="primary"):
            try:
                tasks.add_task(user["id"], title)
            except ValueError as error:
                st.error(str(error))
    todo = tasks.list_tasks(user["id"])
    if not todo:
        tile("Nothing here yet ✏️", "", "Add your first task.", "blue")
        return
    done = sum(t["done"] for t in todo)
    st.progress(done / len(todo), text=f"{done} of {len(todo)} completed")
    for heading, state in (("Pending", 0), ("Completed", 1)):
        st.subheader(heading)
        for task in [t for t in todo if t["done"] == state]:
            left, right = st.columns([5, 1])
            label = task["title"]
            for mark in "\\`*_[]<>#:$~!":
                label = label.replace(mark, "\\" + mark)
            checked = left.checkbox(label, value=bool(task["done"]), key=f"task_{task['id']}")
            if checked != bool(task["done"]):
                tasks.set_done(user["id"], task["id"], checked)
                st.rerun()
            if right.button("🗑️", key=f"delete_{task['id']}", help="Delete task"):
                tasks.delete_task(user["id"], task["id"])
                st.rerun()


def profile_page(user: dict, profile: dict) -> None:
    st.title("🙂 My profile")
    picture, info = st.columns([1, 2])
    avatar = profiles.get_avatar(user["id"])
    with picture:
        if avatar:
            st.image(avatar, width=180)
        else:
            st.markdown('<div class="card blue avatar">🧑‍🎓</div>', unsafe_allow_html=True)
    with info:
        rows = [("Full name", user["name"]), ("Email", profiles.get_email(user["id"]))]
        rows += [(label, profile.get(f, "Not added")) for f, label in profiles.TEXT_FIELDS.items()]
        rows += [(label, profile.get(f, "Not added"))
                 for f, label in profiles.PARENT_FIELDS.items()]
        rows += [("Internet access", profile.get("internet", "Not added").capitalize())]
        st.table(pd.DataFrame(rows, columns=["Detail", "Value"]).set_index("Detail"))
    numbers = progress_numbers(user["id"], profile)
    records = numbers["records"]
    middles = numbers["middles"]
    change = middles[-1] - middles[0] if len(middles) > 1 else None
    previous = profile.get("prev_percentage")
    cards = [("Previous semester", show(previous), "pink"),
             ("Latest prediction", show(numbers["latest"]), "yellow"),
             ("Target goal", show(numbers["target"]), "blue"),
             ("Tasks completed", str(numbers["done"]), "yellow"),
             ("Change since first", "-" if change is None else f"{change:+.1f}", "blue")]
    for column, (title, big, colour) in zip(st.columns(5), cards):
        with column:
            tile(title, big, "", colour)
    if st.button("✏️ Edit Profile", type="primary"):
        st.session_state["editing"] = not st.session_state.get("editing", False)
    if st.session_state.get("editing"):
        upload = st.file_uploader("New profile picture", type=["png", "jpg", "jpeg"])
        if upload is not None and st.button("Save picture"):
            try:
                profiles.save_avatar(user["id"], upload.getvalue())
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if details_form(user["id"], profile):
            st.session_state["editing"] = False
            st.rerun()


def student_area() -> None:
    user = st.session_state["user"]
    profile = profiles.load_profile(user["id"])
    if not profile.get("setup_complete"):
        brand()
        st.header("Set up your profile")
        st.write("You only need to do this once.")
        if details_form(user["id"], profile):
            st.session_state["welcome"] = True
            go("dashboard")
        if st.button("Log out"):
            logout()
        return
    if st.session_state.pop("welcome", False):
        splash()
    page = st.session_state.get("page", "dashboard")
    with st.sidebar:
        st.title("GradUP 🎓")
        for label, target in NAV:
            if st.button(label, key=f"nav_{target}", width="stretch",
                         type="primary" if page == target else "secondary"):
                st.session_state["editing"] = False
                go(target)
        if st.button("🚪 Log out", width="stretch"):
            logout()
        st.markdown(f"---\n**{TAGLINE}**")
    if page == "graph":
        forecast_history_page(user)
    elif page == "subjects":
        subjects_page(user)
    elif page == "forecast":
        forecast_page(user)
    elif page == "forecast_result" and "forecast" in st.session_state:
        forecast_result_page()
    elif page == "tasks":
        tasks_page(user)
    elif page == "profile":
        profile_page(user, profile)
    else:
        dashboard(user, profile)
