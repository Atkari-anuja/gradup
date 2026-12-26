"""Storage for semester records, subjects, forecasts and actual results."""
import json
from datetime import datetime, timezone

from src.database import connect
from src.profiles import _store, load_profile

ACADEMIC_FIELDS = {  # field: (label, maximum)
    "prev_percentage": ("Previous semester percentage", 100.0),
    "prev_cgpa": ("Previous semester CGPA", 10.0),
    "target_percentage": ("Target percentage this semester", 100.0),
    "target_cgpa": ("Target CGPA this semester", 10.0),
}


def save_academics(user_id: int, values: dict) -> None:
    clean = {}
    for field, (label, top) in ACADEMIC_FIELDS.items():
        value = values.get(field)
        if value is None or not 0 < value <= top:
            raise ValueError(f"{label} must be above 0 and at most {top:g}.")
        clean[field] = float(value)
    _store(user_id, load_profile(user_id) | clean)


def list_subjects(user_id: int) -> list:
    with connect() as db:
        rows = db.execute("SELECT id, name, tests FROM subjects WHERE user_id=? ORDER BY id",
                          (user_id,)).fetchall()
    return [dict(row) | {"tests": json.loads(row["tests"])} for row in rows]


def _check_name(user_id: int, name: str, subject_id=None) -> str:
    name = (name or "").strip()
    if not 1 <= len(name) <= 60:
        raise ValueError("Enter a subject name (up to 60 characters).")
    if any(s["name"].lower() == name.lower() and s["id"] != subject_id
           for s in list_subjects(user_id)):
        raise ValueError("You already have a subject with that name.")
    return name


def add_subject(user_id: int, name: str) -> None:
    name = _check_name(user_id, name)
    with connect() as db:
        db.execute("INSERT INTO subjects(user_id, name) VALUES(?,?)", (user_id, name))


def save_subject(user_id: int, subject_id: int, name: str, tests: list) -> None:
    """tests: [{"marks": 0-100, "date": "YYYY-MM-DD" or None}]"""
    name = _check_name(user_id, name, subject_id)
    if any(t["marks"] is None or not 0 <= t["marks"] <= 100 for t in tests):
        raise ValueError("Enter marks from 0 to 100 for every test.")
    with connect() as db:
        db.execute("UPDATE subjects SET name=?, tests=? WHERE id=? AND user_id=?",
                   (name, json.dumps(tests), subject_id, user_id))


def delete_subject(user_id: int, subject_id: int) -> None:
    with connect() as db:
        db.execute("DELETE FROM subjects WHERE id=? AND user_id=?", (subject_id, user_id))


def save_forecast(user_id: int, data: dict) -> dict:
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as db:
        cursor = db.execute("INSERT INTO forecasts(user_id, created_at, data) VALUES(?,?,?)",
                            (user_id, created, json.dumps(data)))
    return data | {"id": cursor.lastrowid, "created_at": created}


def list_forecasts(user_id: int) -> list:
    with connect() as db:
        rows = db.execute("SELECT id, created_at, data FROM forecasts WHERE user_id=? "
                          "ORDER BY id", (user_id,)).fetchall()
    return [json.loads(r["data"]) | {"id": r["id"], "created_at": r["created_at"]} for r in rows]
