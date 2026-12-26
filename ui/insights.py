"""Admin area: the dataset and model views from the original dashboard."""
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from src import data_loader
from src.preprocessing import TARGET

REPORTS = data_loader.ROOT / "reports"


def data_tab() -> None:
    try:
        data = data_loader.load_data()
    except (FileNotFoundError, ValueError) as error:
        st.info(str(error))
        return
    st.plotly_chart(px.histogram(data, x=TARGET, title="Final grade distribution (dataset, 0-20)"))
    column = st.selectbox("Compare grades by", ["studytime", "failures", "goout",
                                                "higher", "schoolsup", "internet"])
    st.plotly_chart(px.box(data, x=column, y=TARGET))
    st.plotly_chart(px.scatter(data, x="absences", y=TARGET, title="Absences and grade"))


def model_tab() -> None:
    metrics_path = REPORTS / "model_metrics.json"
    importance_path = REPORTS / "feature_importance.csv"
    if not (metrics_path.exists() and importance_path.exists()):
        st.info("Train the model to see its evaluation.")
        return
    report = json.loads(metrics_path.read_text(encoding="utf-8"))
    st.subheader(f"Selected model: {report['best_model']}")
    st.table(pd.DataFrame({name: m["test"] for name, m in report["models"].items()}).T)
    st.caption("Held-out test metrics on the 0-20 scale.")
    top = pd.read_csv(importance_path).head(12)
    figure = px.bar(top, x="importance", y="feature", orientation="h", error_x="std")
    figure.update_yaxes(autorange="reversed")
    st.plotly_chart(figure)
    st.caption("Importance shows what the model relies on, not what causes grades.")
