"""Subject predictions, semester totals and recommendations."""
import numpy as np

from src import academics, forecast_model
from src.profiles import load_profile
from src.student_service import study_category

REVISION = ["Rarely", "Once a week", "2-3 times a week", "Daily"]
HABITS = {"daily_hours": (0, 16), "study_days": (0, 7), "syllabus": (0, 100),
          "practice_questions": (0, 100000), "attendance": (0, 100)}


def stats(tests: list) -> dict:
    """Average, highest, lowest and trend of marks listed in the order taken."""
    marks = [t["marks"] for t in tests]
    if not marks:
        return {"count": 0, "average": None, "high": None, "low": None,
                "slope": 0.0, "trend": None}
    slope, trend = 0.0, None
    if len(marks) > 1:
        x = np.arange(len(marks))
        slope, start = np.polyfit(x, marks, 1)
        scatter = float(np.std(marks - (slope * x + start)))
        trend = ("inconsistent" if scatter > 7 else "improving" if slope > 2
                 else "declining" if slope < -2 else "steady")
    return {"count": len(marks), "average": float(np.mean(marks)), "high": max(marks),
            "low": min(marks), "slope": float(slope), "trend": trend}


def demo_cgpa(percentage: float) -> float:
    """Simplified demonstration formula, not any university's official rule."""
    return min(10.0, percentage / 9.5)


def target_status(low: float, high: float, target: float) -> str:
    middle = (low + high) / 2
    if middle >= target:
        return "On track"
    return "Close to target" if high >= target and target - middle <= 10 else "Below target"


def performance_status(mark: float) -> str:
    if mark >= 75:
        return "Strong"
    if mark >= 60:
        return "Good"
    return "Needs work" if mark >= 40 else "At risk"


def advice(subject: dict, habits: dict, target: float) -> list:
    s, name, tips = subject["stats"], subject["name"], []
    if s["average"] < 60:
        tips.append(f"{name} averages {s['average']:.0f}. Rebuild the basics and redo every "
                    "question you lost marks on.")
    elif s["average"] >= 75 and s["trend"] in ("steady", "improving"):
        tips.append(f"{name} is a strength. One timed paper a week will help you keep it.")
    if s["trend"] == "declining":
        tips.append(f"Scores are falling (latest {subject['tests'][-1]['marks']:g}). Revisit "
                    "the topics from your last two tests first.")
    elif s["trend"] == "inconsistent":
        tips.append(f"Scores swing from {s['low']:g} to {s['high']:g}. Add revision for the "
                    "topics behind your low tests.")
    elif s["trend"] == "improving":
        tips.append("You are improving. Keep the same method and raise question difficulty.")
    elif s["count"] == 1:
        tips.append("Add another test to see your trend.")
    if target > s["average"]:
        tips.append(f"You are {target - s['average']:.0f} marks under your {target:g}% target "
                    "on tests so far.")
        if habits["syllabus"] < 80:
            tips.append(f"{100 - habits['syllabus']:g}% of the syllabus remains. Finish the "
                        f"high-weight units of {name}.")
        if habits["practice_questions"] < 100:
            tips.append(f"Add practice questions for {name} each week.")
    return tips


def make_forecast(user_id: int, habits: dict, model: dict = None) -> dict:
    profile = load_profile(user_id)
    if any(f not in profile for f in academics.ACADEMIC_FIELDS):
        raise ValueError("Save your previous results and targets first.")
    for field, (low, high) in HABITS.items():
        if habits.get(field) is None or not low <= habits[field] <= high:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} must be {low} to {high}.")
    if habits.get("revision") not in REVISION:
        raise ValueError("Choose your revision frequency.")
    subjects = academics.list_subjects(user_id)
    if not subjects:
        raise ValueError("Add your subjects and test marks first.")
    untested = [s["name"] for s in subjects if not s["tests"]]
    if untested:
        raise ValueError(f"Add at least one test mark for: {', '.join(untested)}.")
    model = model or forecast_model.ensure_model()
    target = profile["target_percentage"]
    weekly = habits["daily_hours"] * habits["study_days"]
    for s in subjects:
        s["stats"] = stats(s["tests"])
        result = forecast_model.predict(model, s["stats"]["average"], s["stats"]["slope"],
                                        study_category(weekly))
        s.update(result, target=target, status=performance_status(result["point"]),
                 advice=advice(s, habits, target))
    weights = [5 + max(target - s["point"], 0) for s in subjects]
    for s, weight in zip(subjects, weights):
        s["hours"] = round(weekly * weight / sum(weights), 1)
    low, high = (float(np.mean([s["range"][i] for s in subjects])) for i in (0, 1))
    ranked = sorted(subjects, key=lambda s: s["point"])
    plan = [f"Give the most time to {ranked[0]['name']}; {ranked[-1]['name']} is currently "
            "your strongest."] if len(ranked) > 1 else []
    if habits["revision"] in ("Rarely", "Once a week"):
        plan.append("Revise at least two to three times a week.")
    if habits["attendance"] < 75:
        plan.append("Attendance is below 75%. Attend more classes and check your college rule.")
    data = {"academics": {f: profile[f] for f in academics.ACADEMIC_FIELDS}, "habits": habits,
            "subjects": subjects, "method": "UCI-trained model", "plan": plan,
            "overall": {"percentage": (low, high), "covered": len(subjects),
                        "total": len(subjects), "cgpa": (demo_cgpa(low), demo_cgpa(high))}}
    return academics.save_forecast(user_id, data)
