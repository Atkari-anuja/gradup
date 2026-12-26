"""Subject forecast tests. All records here are synthetic and only exercise the code."""
import numpy as np
import pandas as pd
import pytest

from src import academics, auth, forecast, forecast_model

HABITS = {"daily_hours": 3.0, "study_days": 5, "revision": "Once a week", "syllabus": 60,
          "practice_questions": 20, "attendance": 70}


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setenv("GRADUP_DB", str(tmp_path / "test.db"))


def fake_records(n=600):
    rng = np.random.default_rng(0)
    g1 = rng.integers(5, 18, n)
    g2 = np.clip(g1 + rng.integers(-3, 4, n), 1, 20)
    data = {c: rng.integers(0, 30, n) for c in forecast_model.IDENTITY}
    data.update(G1=g1, G2=g2, G3=np.clip(g2 + rng.integers(-2, 3, n), 1, 20),
                studytime=rng.integers(1, 5, n))
    return pd.DataFrame(data)


def setup_student(email="f@example.com"):
    user = auth.signup("Fay Roy", email, "long-password", "long-password")["id"]
    academics.save_academics(user, {"prev_percentage": 75, "prev_cgpa": 8,
                                    "target_percentage": 85, "target_cgpa": 9})
    for name, marks in (("Maths", (55, 68, 75, 82)), ("Networks", (50, 48))):
        academics.add_subject(user, name)
        subject = academics.list_subjects(user)[-1]["id"]
        academics.save_subject(user, subject, name, [{"marks": m} for m in marks])
    return user


@pytest.mark.parametrize("marks,trend", [((55, 68, 75, 82), "improving"),
                                         ((80, 70, 60), "declining"),
                                         ((80, 45, 85, 50), "inconsistent"),
                                         ((70, 71), "steady")])
def test_trends(marks, trend):
    assert forecast.stats([{"marks": m} for m in marks])["trend"] == trend


def test_prediction_totals_and_privacy(tmp_path):
    report = forecast_model.train(fake_records(), tmp_path)
    assert report["best_model"] in report["models"]
    model = forecast_model.ensure_model(tmp_path)
    first, second = setup_student(), setup_student("g@example.com")
    result = forecast.make_forecast(first, HABITS, model)
    maths, networks = result["subjects"]
    assert maths["point"] > networks["point"]
    assert all(0 <= s["range"][0] <= s["range"][1] <= 100 for s in result["subjects"])
    low = np.mean([s["range"][0] for s in result["subjects"]])
    assert result["overall"]["percentage"][0] == pytest.approx(low)
    assert len(academics.list_forecasts(first)) == 1
    assert academics.list_forecasts(second) == []


def test_status_and_cgpa():
    assert forecast.target_status(80, 90, 80) == "On track"
    assert forecast.target_status(70, 82, 80) == "Close to target"
    assert forecast.target_status(40, 50, 80) == "Below target"
    assert forecast.demo_cgpa(100) == 10
