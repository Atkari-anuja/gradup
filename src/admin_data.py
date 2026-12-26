"""Read-only data access for administrators.

The connection is opened with SQLite's mode=ro, so admin screens cannot change records.
Password hashes are never selected.
"""
import json
import os
import sqlite3
from pathlib import Path

from src.database import ROOT, connect


def load_students(admin: str) -> list:
    """Every student with profile, subjects and saved predictions."""
    with connect():
        pass  # make sure the tables exist before opening read-only
    path = Path(os.environ.get("GRADUP_DB", ROOT / "data" / "gradup.db")).resolve()
    db = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        if not admin or not db.execute("SELECT 1 FROM admins WHERE username=?",
                                       (admin,)).fetchone():
            raise PermissionError("Administrator access is required.")
        students = {r["id"]: dict(r) | {"profile": {}, "subjects": [], "forecasts": [],
                                        "quick": []}
                    for r in db.execute("SELECT id, name, email FROM users ORDER BY name")}
        for r in db.execute("SELECT user_id, data FROM profiles"):
            students[r["user_id"]]["profile"] = json.loads(r["data"])
        for r in db.execute("SELECT user_id, name, tests FROM subjects ORDER BY id"):
            students[r["user_id"]]["subjects"].append(
                {"name": r["name"], "tests": json.loads(r["tests"])})
        for r in db.execute("SELECT user_id, created_at, data FROM forecasts ORDER BY id"):
            students[r["user_id"]]["forecasts"].append(
                json.loads(r["data"]) | {"created_at": r["created_at"]})
        for r in db.execute("SELECT user_id, created_at, score, letter FROM predictions "
                            "ORDER BY id"):
            students[r["user_id"]]["quick"].append(dict(r))
        return list(students.values())
    finally:
        db.close()
