"""Subjects, semester forecast, results and forecast history."""
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go_
import streamlit as st

from src import academics, forecast, forecast_model, reports
from src.profiles import load_profile
from ui.neo import tile
from ui.theme import go


def _chart(figure) -> None:
    figure.update_layout(paper_bgcolor="#fff", plot_bgcolor="#fff", font_color="#111")
    st.plotly_chart(figure, width="stretch", theme=None)


def _text(low_high, digits=0) -> str:
    if not low_high:
        return "Not enough data"
    return f"{low_high[0]:.{digits}f} – {low_high[1]:.{digits}f}"


def subjects_page(user: dict) -> None:
    st.title("📚 Subjects and tests")
    with st.form("add_subject", clear_on_submit=True):
        name = st.text_input("Subject name", max_chars=60)
        if st.form_submit_button("Add subject", type="primary"):
            try:
                academics.add_subject(user["id"], name)
            except ValueError as error:
                st.error(str(error))
    records = academics.list_subjects(user["id"])
    if not records:
        tile("No subjects yet", "", "Add each subject you are taking this semester.", "blue")
    for subject in records:
        sid, tests = subject["id"], subject["tests"]
        summary = forecast.stats(tests)
        average = "-" if summary["average"] is None else f"{summary['average']:.1f}"
        tile(subject["name"], average,
             f"{summary['count']} tests | high {summary['high']} | low {summary['low']} | "
             f"trend {summary['trend'] or 'needs 2 tests'}", "yellow")
        with st.expander("Edit subject and test marks"):
            new_name = st.text_input("Name", subject["name"], key=f"name{sid}")
            count = st.number_input("Number of tests attempted", 0, None, len(tests), 1,
                                    key=f"count{sid}")
            st.caption("Enter tests in the order you took them.")
            entries = []
            for i in range(int(count)):
                marks = st.number_input(
                    f"Test {i + 1} marks /100", 0.0, 100.0,
                    tests[i]["marks"] if i < len(tests) else None, key=f"m{sid}_{i}")
                entries.append({"marks": marks})
            if st.button("Save subject", key=f"save{sid}", type="primary"):
                try:
                    academics.save_subject(user["id"], sid, new_name, entries)
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))
            if st.button("Remove subject", key=f"remove{sid}"):
                academics.delete_subject(user["id"], sid)
                st.rerun()


def forecast_page(user: dict) -> None:
    st.title("🚀 Predict My Score")
    st.caption("The model uses your test average, test trend and weekly study time. It was "
               "trained on Portuguese school maths and language records. Everything else here "
               "is used for targets and advice only.")
    profile = load_profile(user["id"])
    st.subheader("1. Previous semester and targets")
    with st.form("academics"):
        values = {f: st.number_input(label, 0.0, top, profile.get(f), key=f"a_{f}")
                  for f, (label, top) in academics.ACADEMIC_FIELDS.items()}
        if st.form_submit_button("Save results and targets"):
            try:
                academics.save_academics(user["id"], values)
                st.success("Saved.")
            except ValueError as error:
                st.error(str(error))
    st.subheader("2. Subjects and tests")
    records = academics.list_subjects(user["id"])
    st.write(", ".join(f"{s['name']} ({len(s['tests'])} tests)" for s in records)
             or "No subjects yet.")
    if st.button("Add or edit subjects"):
        go("subjects")
    st.subheader("3. Current preparation")
    key = f"s{st.session_state.get('semester_form', 0)}"
    with st.form(key):
        habits = {
            "syllabus": st.number_input("Syllabus completed (%)", 0, 100, None, key=f"{key}y"),
            "attendance": st.number_input("Attendance (%)", 0, 100, None, key=f"{key}a"),
            "daily_hours": st.number_input("Study hours per day", 0.0, 16.0, None, 0.5,
                                           key=f"{key}h"),
            "study_days": st.number_input("Study days per week", 0, 7, None, 1, key=f"{key}d"),
            "revision": st.selectbox("Revision frequency", forecast.REVISION, index=None,
                                     key=f"{key}r"),
            "practice_questions": st.number_input(
                "Practice questions solved", 0, 100000, None, key=f"{key}q")}
        submitted = st.form_submit_button("Show my prediction", type="primary")
    if submitted:
        try:
            with st.spinner("Predicting..."):
                result = forecast.make_forecast(user["id"], habits)
        except (ValueError, RuntimeError) as error:
            st.error(str(error))
            return
        st.session_state["forecast"] = result
        st.session_state["semester_form"] = st.session_state.get("semester_form", 0) + 1
        go("forecast_result")


def show_forecast(result: dict) -> None:
    goals, overall = result["academics"], result["overall"]
    st.caption(f"Method: {result['method']}. Estimates, not promises.")
    if overall:
        low, high = overall["percentage"]
        a, b, c = st.columns(3)
        with a:
            tile("Expected percentage", _text(overall["percentage"]),
                 f"Target {goals['target_percentage']:g}%: "
                 f"{forecast.target_status(low, high, goals['target_percentage'])}", "yellow")
        with b:
            tile("Expected CGPA", _text(overall["cgpa"], 1),
                 f"Target {goals['target_cgpa']:g}: "
                 f"{forecast.target_status(*overall['cgpa'], goals['target_cgpa'])}", "pink")
        with c:
            tile("Previous semester", f"{goals['prev_percentage']:g}%",
                 f"CGPA {goals['prev_cgpa']:g}", "blue")
        st.caption("CGPA is a simplified demo formula (percentage ÷ 9.5, capped at 10), not "
                   "an official one. The semester range averages the subjects equally.")
    st.subheader("Subject by subject")
    for s in result["subjects"]:
        summary = s["stats"]
        average = "-" if summary["average"] is None else f"{summary['average']:.1f}"
        tile(f"{s['name']} · {s.get('status', '')}", _text(s["range"]),
             f"Out of 100 | test average {average} | trend {summary['trend'] or '-'} | "
             f"suggested {s['hours']} study hours a week", "blue")
        for tip in s["advice"]:
            st.markdown(f"- {tip}")
    for item in result["plan"]:
        st.markdown(f"- {item}")
    ranged = [s for s in result["subjects"] if s["range"]]
    if ranged:
        names = [s["name"] for s in ranged]
        points = [s.get("point", sum(s["range"]) / 2) for s in ranged]
        figure = go_.Figure(go_.Bar(x=names, y=[s["stats"]["average"] for s in ranged],
                                    name="Test average"))
        figure.add_bar(x=names, y=points, name="Predicted", error_y={
            "type": "data", "symmetric": False,
            "array": [max(0, s["range"][1] - p) for s, p in zip(ranged, points)],
            "arrayminus": [max(0, p - s["range"][0]) for s, p in zip(ranged, points)]})
        figure.add_scatter(x=names, y=[s["target"] for s in ranged], mode="markers",
                           name="Target", marker={"symbol": "line-ew-open", "size": 34})
        figure.update_layout(title="Test average, predicted marks and target",
                             barmode="group", yaxis_range=[0, 105])
        _chart(figure)
    tests = [{"Subject": s["name"], "Test": i + 1, "Marks": t["marks"]}
             for s in result["subjects"] for i, t in enumerate(s["tests"])]
    if tests:
        _chart(px.line(pd.DataFrame(tests), x="Test", y="Marks", color="Subject",
                       markers=True, title="Test score progression"))


def download_result(result: dict, key: str) -> None:
    st.download_button("⬇️ Download Result",
                       reports.result_pdf(st.session_state["user"]["name"], result),
                       f"gradup-result-{result['created_at'][:10]}.pdf", "application/pdf",
                       key=key, type="primary")


def forecast_result_page() -> None:
    st.title("Your prediction")
    download_result(st.session_state["forecast"], "download_new")
    show_forecast(st.session_state["forecast"])


def forecast_history_page(user: dict) -> None:
    st.title("📈 My progress")
    records = [r for r in academics.list_forecasts(user["id"]) if r["overall"]]
    if not records:
        tile("No predictions yet", "", "Your saved predictions will appear here.", "yellow")
        return
    rows = [{"Prediction": i + 1, "Low": r["overall"]["percentage"][0],
             "High": r["overall"]["percentage"][1],
             "Target": r["academics"]["target_percentage"]} for i, r in enumerate(records)]
    _chart(px.line(pd.DataFrame(rows), x="Prediction", y=["Low", "High", "Target"],
                   markers=True, title="Expected percentage over time"))
    if len(records) > 1:
        before, now = (sum(r["overall"]["percentage"]) / 2 for r in records[-2:])
        tile("Change since last prediction", f"{now - before:+.1f}",
             "percentage points (middle of range)", "pink")
    labels = {r["id"]: datetime.fromisoformat(r["created_at"]).astimezone()
              .strftime("%d %b %Y, %H:%M:%S") for r in reversed(records)}
    chosen = st.selectbox("Open a prediction", list(labels), format_func=labels.get)
    record = next(r for r in records if r["id"] == chosen)
    download_result(record, "download_history")
    show_forecast(record)
