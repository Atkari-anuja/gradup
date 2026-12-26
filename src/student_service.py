"""Profiles, predictions and history. Every query is scoped to one user id."""
import json
from datetime import datetime, timezone

from src.database import connect
from src.predict import predict_student
from src.preprocessing import CATEGORICAL, FEATURES, NUMERIC

STATIC_FIELDS = ["age", "sex", "school", "address", "famsize", "Pstatus", "Medu", "Fedu",
                 "Mjob", "Fjob", "guardian", "reason", "nursery", "traveltime", "internet"]
DYNAMIC_FIELDS = [f for f in FEATURES if f not in STATIC_FIELDS]
# Collected for recommendations only; the model never sees these.
HABIT_FIELDS = ["daily_hours", "study_days", "revision_days", "practice_tests", "sleep_hours"]


def is_valid(field: str, value) -> bool:
    if field in NUMERIC:
        _, low, high, _ = NUMERIC[field]
        return isinstance(value, (int, float)) and low <= value <= high
    return value in CATEGORICAL[field][1]


def get_profile(user_id: int) -> dict:
    with connect() as db:
        row = db.execute("SELECT data FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    return json.loads(row["data"]) if row else {}


def save_profile(user_id: int, values: dict) -> None:
    """Merge valid static answers into the stored profile; blanks are ignored."""
    values = {k: v for k, v in values.items() if v is not None}
    bad = [k for k, v in values.items() if k not in STATIC_FIELDS or not is_valid(k, v)]
    if bad:
        raise ValueError(f"Invalid profile fields: {bad}")
    data = get_profile(user_id) | values
    with connect() as db:
        db.execute("INSERT INTO profiles(user_id, data) VALUES(?,?) "
                   "ON CONFLICT(user_id) DO UPDATE SET data=excluded.data",
                   (user_id, json.dumps(data)))


def missing_fields(profile: dict) -> list:
    return [f for f in STATIC_FIELDS if f not in profile or not is_valid(f, profile[f])]


def completion(profile: dict) -> float:
    return 1 - len(missing_fields(profile)) / len(STATIC_FIELDS)


def study_category(weekly_hours: float) -> int:
    """Map hours to the dataset's studytime code: <2, 2-5, 5-10, >10."""
    if weekly_hours < 2:
        return 1
    if weekly_hours <= 5:
        return 2
    return 3 if weekly_hours <= 10 else 4


def letter_grade(score: float) -> str:
    for threshold, letter in ((9, "A"), (8, "B"), (7, "C"), (5, "D")):
        if score >= threshold:
            return letter
    return "F"


def make_prediction(user_id: int, fresh: dict, model=None) -> dict:
    """Combine the saved profile with freshly entered answers, predict and store."""
    profile = get_profile(user_id)
    if missing_fields(profile):
        raise ValueError("Complete your profile before predicting.")
    needed = [f for f in DYNAMIC_FIELDS if f != "studytime"] + HABIT_FIELDS
    blank = [f for f in needed if fresh.get(f) is None]
    if blank:
        raise ValueError(f"Answer every question. {len(blank)} still blank.")
    limits = {"daily_hours": (0, 12), "study_days": (0, 7), "revision_days": (0, 7),
              "sleep_hours": (0, 16)}
    for field, (low, high) in limits.items():
        if not low <= fresh[field] <= high:
            raise ValueError(f"{field.replace('_', ' ')} must be from {low} to {high}.")
    if fresh["practice_tests"] not in ("yes", "no"):
        raise ValueError("Say whether you take practice tests.")
    weekly = fresh["daily_hours"] * fresh["study_days"]
    record = {f: profile[f] for f in STATIC_FIELDS}
    record.update({f: fresh[f] for f in DYNAMIC_FIELDS if f != "studytime"})
    record["studytime"] = study_category(weekly)
    result = predict_student(record, model)  # validates all 30 features
    score = round(result["grade"] / 2, 2)
    inputs = {f: record[f] for f in DYNAMIC_FIELDS} | {f: fresh[f] for f in HABIT_FIELDS}
    inputs["weekly_hours"] = weekly
    saved = {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "score": score, "letter": letter_grade(score),
             "category": result["category"], "inputs": inputs}
    with connect() as db:
        db.execute("INSERT INTO predictions(user_id, created_at, score, letter, category, inputs)"
                   " VALUES(?,?,?,?,?,?)", (user_id, saved["created_at"], score,
                                            saved["letter"], saved["category"], json.dumps(inputs)))
    return saved


def history(user_id: int) -> list:
    """This student's predictions, oldest first."""
    with connect() as db:
        rows = db.execute("SELECT created_at, score, letter, category, inputs FROM predictions "
                          "WHERE user_id=? ORDER BY id", (user_id,)).fetchall()
    return [dict(row) | {"inputs": json.loads(row["inputs"])} for row in rows]
