"""Habit Score: a simple rule-based rating, separate from the ML prediction."""

EXERCISE_POINTS = {"Never": 0, "1-2 days a week": 10,
                   "3-4 days a week": 20, "5+ days a week": 20}
RULES = ("Five habits, 20 points each. Study: 20 or more hours a week. Sleep: 7-9 hours "
         "(minus 5 for each hour outside). Practice tests: 4 or more in the last month. "
         "Revisions: 3 or more in the last week. Exercise: 3 or more days a week. "
         "These are GradUP's own guidelines, not learned from data.")


def habit_score(inputs: dict):
    """Return (total, parts), or None for records saved without habit answers."""
    needed = ("daily_hours", "study_days", "sleep_hours", "practice_tests",
              "revisions", "exercise")
    if any(key not in inputs for key in needed):
        return None
    sleep = inputs["sleep_hours"]
    hours_outside = max(7 - sleep, sleep - 9, 0)
    parts = {
        "Study time": min(inputs["daily_hours"] * inputs["study_days"] / 20, 1) * 20,
        "Sleep": max(20 - 5 * hours_outside, 0),
        "Practice tests": min(inputs["practice_tests"] / 4, 1) * 20,
        "Revisions": min(inputs["revisions"] / 3, 1) * 20,
        "Exercise": EXERCISE_POINTS[inputs["exercise"]],
    }
    return round(sum(parts.values())), {name: round(v) for name, v in parts.items()}
