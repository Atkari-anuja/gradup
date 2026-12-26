from src.habits import habit_score

FULL = {"daily_hours": 7, "study_days": 7, "sleep_hours": 8, "practice_tests": 8,
        "revisions": 10, "exercise": "3-4 days a week"}


def test_habit_score():
    assert habit_score(FULL)[0] == 100
    assert habit_score(FULL | {"sleep_hours": 6})[0] == 95
    assert habit_score(FULL | {"exercise": "Never", "practice_tests": 0})[0] == 60
    assert habit_score({"daily_hours": 2}) is None
