"""The student-side model. Run with: python -m src.train_student

It uses only what the student form and profile can honestly supply:
previous marks (dataset G1 as a proxy), weekly study time and internet access.
Parents' education is deliberately left out. G2 is excluded. The original 30-feature model is unchanged.
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src import data_loader
from src.evaluate import feature_importance, regression_metrics
from src.train import SEED, candidate_models

FEATURES = ["previous_grade", "studytime", "internet"]
ROOT = data_loader.ROOT


def training_frame(data: pd.DataFrame) -> pd.DataFrame:
    if "G1" not in data:
        raise ValueError("The dataset needs the G1 column.")
    return pd.DataFrame({
        "previous_grade": pd.to_numeric(data["G1"], errors="coerce"),
        "studytime": data["studytime"],
        "internet": (data["internet"] == "yes").astype(int),
    })


def train_student_model(data: pd.DataFrame, root: Path = ROOT) -> dict:
    """Select by cross-validation, score on a held-out set and save."""
    x_train, x_test, y_train, y_test = train_test_split(
        training_frame(data), data["G3"], test_size=0.2, random_state=SEED)
    folds = KFold(n_splits=5, shuffle=True, random_state=SEED)
    models, scores = {}, {}
    for name, estimator in candidate_models().items():
        model = Pipeline([("impute", SimpleImputer()), ("scale", StandardScaler()),
                          ("model", estimator)])
        cv = cross_validate(model, x_train, y_train, cv=folds,
                            scoring="neg_root_mean_squared_error")
        models[name] = model.fit(x_train, y_train)
        scores[name] = {"cv_RMSE": float(-cv["test_score"].mean()),
                        "test": regression_metrics(y_test, model.predict(x_test))}
    best = min((n for n in scores if not n.startswith("Baseline")),
               key=lambda n: scores[n]["cv_RMSE"])
    report = {"best_model": best, "features": FEATURES, "models": scores,
              "importance": feature_importance(models[best], x_test, y_test)
              .to_dict("records")}
    (root / "models").mkdir(parents=True, exist_ok=True)
    (root / "reports").mkdir(parents=True, exist_ok=True)
    joblib.dump(models[best], root / "models" / "student_model.joblib")
    (root / "reports" / "student_model_metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    return report


def ensure_model(root: Path = ROOT):
    """Load the student model; train it if it is missing or uses other inputs."""
    path = root / "models" / "student_model.joblib"
    if path.exists():
        model = joblib.load(path)
        if list(getattr(model, "feature_names_in_", [])) == FEATURES:
            return model
    if not data_loader.RAW_PATH.exists():
        data_loader.download_dataset()
    train_student_model(data_loader.load_data(), root)
    return joblib.load(path)
