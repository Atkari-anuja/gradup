"""Accounts, isolation and the prediction workflow, on a temporary database."""
import pytest

from src import auth, student_service as service
from src.preprocessing import FEATURES
from src.predict import default_student
from src.recommendations import recommend


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setenv("GRADUP_DB", str(tmp_path / "test.db"))


class FixedModel:
    """Test double that returns a known 0-20 grade."""

    def __init__(self, grade=15.0):
        self.grade = grade

    def predict(self, frame):
        assert list(frame.columns) == FEATURES
        return [self.grade]


def student(email="a@example.com"):
    return auth.signup("Asha Rao", email, "long-password", "long-password")


def answers():
    base = default_student()
    fresh = {f: base[f] for f in service.DYNAMIC_FIELDS if f != "studytime"}
    return fresh | {"daily_hours": 2.0, "study_days": 5, "revision_days": 2,
                    "practice_tests": "no", "sleep_hours": 6.0}


def complete(user_id):
    service.save_profile(user_id, {f: default_student()[f] for f in service.STATIC_FIELDS})


def test_signup_login_and_duplicates():
    user = student()
    assert auth.login("A@example.com", "long-password") == user
    with pytest.raises(auth.AuthError):
        student("A@EXAMPLE.COM")
    with pytest.raises(auth.AuthError):
        auth.login("a@example.com", "wrong-password")
    with pytest.raises(auth.AuthError):
        student("not-an-email")


def test_lockout():
    student()
    for _ in range(auth.MAX_ATTEMPTS):
        with pytest.raises(auth.AuthError):
            auth.login("a@example.com", "wrong-password")
    with pytest.raises(auth.AuthError):
        auth.login("a@example.com", "long-password")


def test_admin_from_environment(monkeypatch):
    assert not auth.bootstrap_admin()
    monkeypatch.setenv("ADMIN_USERNAME", "boss")
    monkeypatch.setenv("ADMIN_PASSWORD", "test-only-password")
    assert auth.bootstrap_admin()
    assert auth.admin_login("boss", "test-only-password") == "boss"


def test_prediction_history_and_isolation():
    first, second = student(), student("b@example.com")
    with pytest.raises(ValueError):
        service.make_prediction(first["id"], answers(), FixedModel())
    complete(first["id"])
    result = service.make_prediction(first["id"], answers(), FixedModel(15.0))
    assert (result["score"], result["letter"]) == (7.5, "C")
    assert result["inputs"]["studytime"] == 3
    assert len(service.history(first["id"])) == 1
    assert service.history(second["id"]) == []
    assert service.get_profile(second["id"]) == {}
    assert recommend(result["score"], result["inputs"])


def test_blank_answer_is_rejected():
    user = student()
    complete(user["id"])
    with pytest.raises(ValueError):
        service.make_prediction(user["id"], answers() | {"absences": None}, FixedModel())


@pytest.mark.parametrize("score,letter", [(10, "A"), (9, "A"), (8.99, "B"), (8, "B"),
                                          (7, "C"), (6.99, "D"), (5, "D"), (4.99, "F")])
def test_letters(score, letter):
    assert service.letter_grade(score) == letter
