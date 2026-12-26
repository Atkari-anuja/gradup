"""Admin access, read-only data and report tests."""
import pytest

from src import admin_data, auth, reports, tasks
from src.reset_students import reset_students

FORECAST = {
    "created_at": "2026-01-02T10:00:00+00:00", "plan": ["Revise weekly."],
    "academics": {"prev_percentage": 75, "prev_cgpa": 8, "target_percentage": 85,
                  "target_cgpa": 9},
    "overall": {"percentage": [70, 82], "cgpa": [7.4, 8.6]},
    "subjects": [{"name": "Maths <A&B>", "range": [68, 84], "advice": ["Practise more."],
                  "stats": {"average": 74.0, "trend": "improving"}}]}


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setenv("GRADUP_DB", str(tmp_path / "test.db"))


def test_admin_only_access_without_hashes():
    auth.signup("Ann Lee", "a@example.com", "long-password", "long-password")
    with pytest.raises(PermissionError):
        admin_data.load_students(None)
    auth.sync_admin("boss", auth.hash_password("test-only-password"))
    assert auth.admin_login("boss", "test-only-password") == "boss"
    student = admin_data.load_students("boss")[0]
    assert student["email"] == "a@example.com" and "password_hash" not in student


def test_reports():
    student = {"name": "=Ann", "email": "a@example.com", "profile": {}, "quick": [],
               "subjects": [{"name": "Maths", "tests": [{"marks": 70}]}],
               "forecasts": [FORECAST]}
    for pdf in (reports.result_pdf("Ann <Lee>", FORECAST), reports.student_pdf(student),
                reports.overall_pdf([student]), reports.overall_pdf([])):
        assert pdf.startswith(b"%PDF")
    assert reports.summary_rows([student])[1][0] == "=Ann"


def test_reset_removes_students_but_keeps_admin():
    auth.sync_admin("boss", auth.hash_password("test-only-password"))
    user = auth.signup("Ann Lee", "a@example.com", "long-password", "long-password")
    tasks.add_task(user["id"], "Read")
    count, backup = reset_students()
    assert count == 1 and backup.exists()
    assert admin_data.load_students("boss") == []
    assert tasks.list_tasks(user["id"]) == []
