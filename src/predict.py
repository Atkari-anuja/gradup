"""Reusable prediction, input validation and risk categorisation."""
from pathlib import Path

import joblib
import pandas as pd

from src.preprocessing import CATEGORICAL, FEATURES, NUMERIC

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "best_model.joblib"


def load_model(path: Path = MODEL_PATH):
    """Load the saved pipeline. Only load model files you trust."""
    if not Path(path).exists():
        raise FileNotFoundError("No trained model. Run `python -m src.train` first.")
    return joblib.load(path)


def validate_input(student: dict) -> pd.DataFrame:
    """Check one student record and return it as a one-row frame."""
    missing = [f for f in FEATURES if f not in student]
    if missing:
        raise ValueError(f"Missing fields: {missing}")
    for name, (_, low, high, _) in NUMERIC.items():
        value = student[name]
        if not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError(f"{name} must be a number from {low} to {high}, got {value!r}")
    for name, (_, options) in CATEGORICAL.items():
        if student[name] not in options:
            raise ValueError(f"{name} must be one of {options}, got {student[name]!r}")
    return pd.DataFrame([{f: student[f] for f in FEATURES}])


def performance_category(grade: float) -> str:
    if grade < 10:
        return "Below pass mark"
    if grade < 14:
        return "Satisfactory"
    if grade < 16:
        return "Good"
    return "Excellent"


def risk_level(grade: float) -> str:
    """Heuristic flag: the pass mark is 10; 10 to <12 is treated as borderline."""
    if grade < 10:
        return "High"
    return "Medium" if grade < 12 else "Low"


def predict_student(student: dict, model=None) -> dict:
    """Predict G3 (clipped to 0-20) with its category and risk level."""
    frame = validate_input(student)
    model = model if model is not None else load_model()
    grade = min(20.0, max(0.0, float(model.predict(frame)[0])))
    return {"grade": round(grade, 1), "category": performance_category(grade),
            "risk": risk_level(grade)}


def default_student() -> dict:
    """An illustrative input record built from the schema defaults."""
    student = {name: spec[3] for name, spec in NUMERIC.items()}
    student.update({name: spec[1][0] for name, spec in CATEGORICAL.items()})
    student.update({"higher": "yes", "internet": "yes"})
    return student


if __name__ == "__main__":
    print(predict_student(default_student()))
