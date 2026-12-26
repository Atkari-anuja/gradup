"""Admin pages. Everything here is view and download only."""
import json
from collections import Counter
from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

from src import data_loader, reports
from src.admin_data import load_students
from ui.insights import data_tab, model_tab
from ui.neo import TAGLINE, brand, splash, tile
from ui.theme import logout

NAV = [("🏠 Dashboard", "dashboard"), ("🧑‍🎓 Students", "students"),
       ("📊 Analytics", "analytics"), ("🧠 Dataset & Model", "model"),
       ("📄 Reports", "reports")]


def chart(figure) -> None:
    figure.update_layout(paper_bgcolor="#fff", plot_bgcolor="#fff", font_color="#111",
                         legend={"orientation": "h", "y": -0.25, "title_text": ""})
    figure.update_traces(marker_line_color="#111", marker_line_width=2,
                         selector={"type": "bar"})
    st.plotly_chart(figure, width="stretch", theme=None)


def table(rows: list) -> None:
    """A plain table, which has no download toolbar."""
    st.table(pd.DataFrame(rows[1:], columns=rows[0]).astype(str).set_index(rows[0][0]))


def overview(students: list) -> None:
    forecasts = [f for s in students for f in s["forecasts"]]
    stamps = [f["created_at"] for f in forecasts] + [q["created_at"] for s in students
                                                    for q in s["quick"]]
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    active = sum(any(datetime.fromisoformat(r["created_at"]) >= cutoff
                     for r in s["forecasts"] + s["quick"]) for s in students)
    complete = sum(bool(s["profile"].get("setup_complete")) for s in students)
    for column, (title, value, note, colour) in zip(st.columns(4), [
            ("Total students", len(students), "accounts", "pink"),
            ("Registered", complete, "profile completed", "yellow"),
            ("Active students", active, "predicted in 30 days", "blue"),
            ("Predictions", len(stamps), "all time", "pink")]):
        with column:
            tile(title, str(value), note, colour)
    if not stamps:
        st.info("Charts appear after the first prediction.")
        return
    days = Counter(stamp[:10] for stamp in stamps)
    figure = px.bar(x=sorted(days), y=[days[d] for d in sorted(days)],
                    labels={"x": "Date (UTC)", "y": "Predictions"}, title="Predictions per day",
                    color_discrete_sequence=["#FF7BAC"])
    figure.update_xaxes(type="category")  # one bar per date, never a time scale
    figure.update_traces(width=0.4)
    chart(figure)


DETAILS = {"institution": "School/College", "class_year": "Class/Year",
           "mother_qualification": "Mother's qualification",
           "father_qualification": "Father's qualification", "internet": "Internet access",
           "prev_percentage": "Previous percentage", "prev_cgpa": "Previous CGPA",
           "target_percentage": "Target percentage", "target_cgpa": "Target CGPA"}


def student_detail(student: dict) -> None:
    profile = student["profile"]
    st.subheader(student["name"])
    table([["Detail", "Value"], ["Email", student["email"]]] +
          [[label, profile[key]] for key, label in DETAILS.items() if key in profile])
    if student["subjects"]:
        st.subheader("Subject tests")
        table([["Subject", "Test", "Marks"]] + [
            [s["name"], i + 1, t["marks"]] for s in student["subjects"]
            for i, t in enumerate(s["tests"])])
    if student["forecasts"] or student["quick"]:
        st.subheader("Prediction history")
    for f in reversed(student["forecasts"]):
        with st.expander(reports.when(f["created_at"])):
            if f.get("overall"):
                st.write(f"Expected percentage {reports.span(f['overall']['percentage'])}")
            table([["Subject", "Predicted range"]] + [
                [s["name"], reports.span(s["range"]) if s["range"] else "-"]
                for s in f["subjects"]])
    if student["quick"]:
        st.caption("Earlier quick predictions (score out of 10)")
        table([["Date", "Score", "Grade"]] + [
            [reports.when(q["created_at"]), q["score"], q["letter"]] for q in student["quick"]])
    if not (student["subjects"] or student["forecasts"] or student["quick"]):
        st.info("No activity yet.")


def pick(students: list, key: str):
    query = st.text_input("Search by name or email", key=f"{key}_search").strip().lower()
    found = {s["id"]: s for s in students
             if query in s["name"].lower() or query in s["email"].lower()}
    if not found:
        st.info("No matching students.")
        return None
    chosen = st.selectbox("Student", list(found), key=key,
                          format_func=lambda i: f"{found[i]['name']} ({found[i]['email']})")
    return found[chosen]


def students_page(students: list) -> None:
    table(reports.summary_rows(students))
    student = pick(students, "view")
    if student:
        student_detail(student)


def analytics(students: list) -> None:
    every = [f for s in students for f in s["forecasts"] if f.get("overall")]
    latest = [s["forecasts"][-1] for s in students if s["forecasts"]]
    middles = [sum(f["overall"]["percentage"]) / 2 for f in every]
    for column, (title, value) in zip(st.columns(3), [
            ("Semester predictions", str(len(every))),
            ("Students predicted", str(len(latest))),
            ("Average expected %", f"{sum(middles) / len(middles):.1f}" if middles else "-")]):
        with column:
            tile(title, value, "", "yellow")
    subjects = pd.DataFrame([
        {"Subject": s["name"].strip().title(), "Test average": s["stats"]["average"],
         "Predicted": s.get("point")} for f in latest for s in f["subjects"]])
    if subjects.empty:
        st.info("The subject chart appears after the first prediction.")
        return
    means = subjects.groupby("Subject", as_index=False).mean(numeric_only=True)
    chart(px.bar(means, x="Subject", y=[c for c in means.columns if c != "Subject"],
                 barmode="group", title="Latest predictions by subject",
                 color_discrete_sequence=["#4DB5FF", "#FF7BAC"]))


def read_report() -> dict:
    path = data_loader.ROOT / "reports" / "subject_model_metrics.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def model_metrics() -> None:
    st.subheader("Model accuracy on unseen students")
    report = read_report()
    if not report:
        st.info("No evaluation yet. The model trains on the first student prediction.")
        return
    best = report["models"][report["best_model"]]
    for column, key in zip(st.columns(3), ["MAE", "RMSE", "R2"]):
        with column:
            unit = "" if key == "R2" else f"{best[key] * 5:.1f} marks out of 100"
            tile("R²" if key == "R2" else key, f"{best[key]:.3f}", unit, "blue")
    st.caption("MAE and RMSE are on the dataset's 0-20 scale. These describe the dataset's "
               "school students, not GradUP users.")
    rows = pd.DataFrame(report["models"]).T.reset_index(names="Model")
    chart(px.bar(rows, x="Model", y=["MAE", "RMSE"], barmode="group", title="Model comparison",
                 color_discrete_sequence=["#4DB5FF", "#FF7BAC"]))


def model_page() -> None:
    report = read_report()
    path = data_loader.ROOT / "models" / "subject_model.joblib"
    trained = (datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %b %Y, %H:%M")
               if path.exists() else "Not trained")
    for column, (title, value, colour) in zip(st.columns(3), [
            ("Status", "Ready" if path.exists() else "Not trained", "yellow"),
            ("Last trained", trained, "pink"),
            ("Records", str(report.get("rows", "-")), "blue")]):
        with column:
            tile(title, value, "", colour)
    st.markdown("**Dataset:** UCI Student Performance (maths and Portuguese), P. Cortez, "
                "[source](https://archive.ics.uci.edu/dataset/320/student+performance), "
                "CC BY 4.0.\n\n**Features:** test average, test trend, weekly study time. "
                "**Target:** final grade G3.\n\n**Records** counts rows used for training, "
                "calibration and testing together.")
    if report:
        st.write(f"Selected algorithm: **{report['best_model']}**. 80% range coverage on test "
                 f"data: {report['coverage']:.0%}; mean width "
                 f"{report['mean_width_out_of_100']:.0f} marks.")
    model_metrics()
    with st.expander("Original 30-feature model and dataset explorer"):
        explore, original = st.tabs(["Explore data", "Original model"])
        with explore:
            data_tab()
        with original:
            model_tab()


def reports_page(students: list) -> None:
    st.subheader("All students")
    st.download_button("⬇️ Overall PDF", reports.overall_pdf(students),
                       "gradup-overall.pdf", "application/pdf")
    st.subheader("Individual student")
    student = pick(students, "report")
    if not student:
        return
    st.download_button("⬇️ Student PDF", reports.student_pdf(student),
                       f"gradup-student-{student['id']}.pdf", "application/pdf")
    student_detail(student)


def admin_area() -> None:
    try:
        students = load_students(st.session_state.get("admin"))
    except PermissionError:
        logout()
        return
    if st.session_state.pop("welcome", False):
        splash()
    page = st.session_state.get("admin_page", "dashboard")
    with st.sidebar:
        st.title("GradUP Admin 🛡️")
        for label, target in NAV:
            if st.button(label, key=f"admin_{target}", width="stretch",
                         type="primary" if page == target else "secondary"):
                st.session_state["admin_page"] = target
                st.rerun()
        if st.button("🚪 Log out", width="stretch"):
            logout()
        st.markdown(f"---\n**{TAGLINE}**")
    brand()
    st.header(dict((key, label) for label, key in NAV)[page])
    st.caption("View only")
    if page == "students":
        students_page(students)
    elif page == "analytics":
        analytics(students)
    elif page == "model":
        model_page()
    elif page == "reports":
        reports_page(students)
    else:
        overview(students)
