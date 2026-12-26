"""Turn the saved profile plus a fresh form into a stored prediction."""
import json
from datetime import datetime, timezone

import pandas as pd

from src.database import connect
from src.predict import performance_category
from src.profiles import load_profile, save_target
from src.student_model import FEATURES
from src.student_service import letter_grade, study_category

EXERCISE = ["Never", "1-2 days a week", "3-4 days a week", "5+ days a week"]
LIMITS = {"daily_hours": (0, 12), "sleep_hours": (1, 14), "study_days": (0, 7),
          "practice_tests": (0, 100), "revisions": (0, 100), "previous_score": (0, 10),
          "target_goal": (0.5, 10)}
LABELS = {"daily_hours": "Daily study hours", "sleep_hours": "Sleep hours",
          "study_days": "Study days per week", "practice_tests": "Practice tests",
          "revisions": "Revisions", "previous_score": "Previous class marks (out of 10)",
          "target_goal": "Target goal", "exercise": "Exercise habit"}


def predict_score(user_id: int, form: dict, model) -> dict:
    profile = load_profile(user_id)
    if not profile.get("setup_complete"):
        raise ValueError("Complete your profile first.")
    for field, (low, high) in LIMITS.items():
        value = form.get(field)
        if value is None or not low <= value <= high:
            raise ValueError(f"{LABELS[field]} must be from {low} to {high}.")
    if form.get("exercise") not in EXERCISE:
        raise ValueError("Choose your exercise habit.")
    row = {"previous_grade": form["previous_score"] * 2,  # out of 10 to the dataset's 0-20
           "studytime": study_category(form["daily_hours"] * form["study_days"]),
           "internet": int(profile["internet"] == "yes")}
    grade = min(20.0, max(0.0, float(model.predict(pd.DataFrame([row])[FEATURES])[0])))
    score = round(grade / 2, 2)
    inputs = {field: form[field] for field in LABELS}
    result = {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "score": score, "letter": letter_grade(score),
              "category": performance_category(score * 2), "inputs": inputs}
    save_target(user_id, form["target_goal"])
    with connect() as db:
        db.execute("INSERT INTO predictions(user_id, created_at, score, letter, category, inputs)"
                   " VALUES(?,?,?,?,?,?)", (user_id, result["created_at"], score,
                   result["letter"], result["category"], json.dumps(inputs)))
    return result
