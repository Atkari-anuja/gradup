"""Student-side profile, task, model and prediction tests."""
import io

import numpy as np
import pytest
from PIL import Image

from src import auth, profiles, score, student_service, tasks
from src.predict import default_student
from src.student_model import ensure_model, train_student_model


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setenv("GRADUP_DB", str(tmp_path / "test.db"))


def new_user(email="s@example.com"):
    return auth.signup("Sam Lee", email, "long-password", "long-password")["id"]


FORM = {"daily_hours": 2.0, "sleep_hours": 6.0, "study_days": 4, "practice_tests": 1,
        "revisions": 2, "exercise": "Never", "previous_score": 7.0, "target_goal": 8.0}


def test_model_and_prediction(synthetic_data, tmp_path):
    synthetic_data["G1"] = np.arange(len(synthetic_data)) % 21
    train_student_model(synthetic_data, tmp_path)
    model = ensure_model(tmp_path)
    first, second = new_user(), new_user("t@example.com")
    with pytest.raises(ValueError):
        score.predict_score(first, FORM, model)
    profiles.save_details(first, "City College", "Year 2", "PhD", "12th", "yes")
    result = score.predict_score(first, FORM, model)
    assert 0 <= result["score"] <= 10
    assert len(student_service.history(first)) == 1
    assert student_service.history(second) == []
    assert profiles.load_profile(first)["target_goal"] == 8.0
    with pytest.raises(ValueError):
        score.predict_score(first, FORM | {"previous_score": None}, model)


def test_old_completed_profile_is_not_asked_again():
    user = new_user()
    base = default_student()
    student_service.save_profile(user, {f: base[f] for f in student_service.STATIC_FIELDS})
    assert profiles.load_profile(user)["setup_complete"]


def test_tasks_are_private():
    first, second = new_user(), new_user("t@example.com")
    tasks.add_task(first, "Revise algebra")
    task_id = tasks.list_tasks(first)[0]["id"]
    tasks.set_done(second, task_id, True)
    tasks.delete_task(second, task_id)
    assert tasks.list_tasks(second) == []
    assert tasks.list_tasks(first)[0]["done"] == 0
    tasks.set_done(first, task_id, True)
    assert tasks.list_tasks(first)[0]["done"] == 1
    tasks.delete_task(first, task_id)
    assert tasks.list_tasks(first) == []


def test_avatar_validation():
    user = new_user()
    buffer = io.BytesIO()
    Image.new("RGB", (600, 600)).save(buffer, "PNG")
    profiles.save_avatar(user, buffer.getvalue())
    assert profiles.get_avatar(user)
    with pytest.raises(ValueError):
        profiles.save_avatar(user, b"not an image")
