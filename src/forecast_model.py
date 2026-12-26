"""Subject mark model trained on UCI Student Performance (maths and Portuguese).

Inputs: average of earlier term grades, their trend, and weekly study time.
Target: the final grade (G3). Ranges use conformalized quantile regression.
"""
import io
import json
import urllib.request
import zipfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_validate

from src import data_loader
from src.evaluate import regression_metrics

ROOT = Path(__file__).resolve().parents[1]
FILES = ["student-mat.csv", "student-por.csv"]
FEATURES = ["test_average", "test_trend", "studytime"]
# Columns that identify the same pupil in both files, to stop leakage across splits.
IDENTITY = ["school", "sex", "age", "address", "famsize", "Pstatus", "Medu", "Fedu",
            "Mjob", "Fjob", "reason", "nursery", "internet"]
LEVEL, SEED = 0.8, 42


def load_records(raw: Path = None) -> pd.DataFrame:
    """Read both subject files, downloading them on first use."""
    raw = raw or data_loader.RAW_PATH.parent
    if not all((raw / name).exists() for name in FILES):
        try:
            with urllib.request.urlopen(data_loader.DATA_URL, timeout=60) as response:
                archive = zipfile.ZipFile(io.BytesIO(response.read()))
            raw.mkdir(parents=True, exist_ok=True)
            for name in FILES:
                (raw / name).write_bytes(data_loader._find_member(archive, name))
        except (OSError, TypeError, zipfile.BadZipFile) as error:
            raise RuntimeError(f"Could not download the dataset ({error}). Copy "
                               f"{' and '.join(FILES)} into {raw}.") from error
    return pd.concat([pd.read_csv(raw / name, sep=None, engine="python") for name in FILES],
                     ignore_index=True)


def training_table(records: pd.DataFrame) -> pd.DataFrame:
    """One row per pupil and subject. Rows with no final mark (G3 = 0) are left out."""
    data = records[records["G3"] > 0]
    return pd.DataFrame({
        "test_average": (data["G1"] + data["G2"]) / 2,
        "test_trend": data["G2"] - data["G1"],
        "studytime": data["studytime"],
        "latest": data["G2"],
        "actual": data["G3"],
        "student": data[IDENTITY].astype(str).agg("|".join, axis=1),
    })


def train(records: pd.DataFrame, root: Path = ROOT) -> dict:
    """Compare three models, calibrate ranges and score on unseen students."""
    table = training_table(records)
    split = GroupShuffleSplit(1, test_size=0.2, random_state=SEED)
    rest_i, test_i = next(split.split(table, groups=table["student"]))
    rest, test = table.iloc[rest_i], table.iloc[test_i]
    split = GroupShuffleSplit(1, test_size=0.25, random_state=SEED)
    fit_i, cal_i = next(split.split(rest, groups=rest["student"]))
    fit, cal = rest.iloc[fit_i], rest.iloc[cal_i]

    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=300, min_samples_leaf=5,
                                               random_state=SEED),
        "Gradient Boosting": GradientBoostingRegressor(max_depth=2, learning_rate=0.05,
                                                       random_state=SEED),
    }
    scores, models = {}, {}
    for name, model in candidates.items():
        cv = cross_validate(model, fit[FEATURES], fit["actual"], groups=fit["student"],
                            cv=GroupKFold(5), scoring="neg_root_mean_squared_error")
        models[name] = model.fit(fit[FEATURES], fit["actual"])
        scores[name] = {"cv_RMSE": float(-cv["test_score"].mean())} | regression_metrics(
            test["actual"], model.predict(test[FEATURES]))
    best = min(scores, key=lambda n: scores[n]["cv_RMSE"])

    quantiles = [GradientBoostingRegressor(
        loss="quantile", alpha=a, max_depth=2, n_estimators=150, learning_rate=0.05,
        min_samples_leaf=15, random_state=SEED).fit(fit[FEATURES], fit["actual"])
        for a in ((1 - LEVEL) / 2, (1 + LEVEL) / 2)]
    low, high = (q.predict(cal[FEATURES]) for q in quantiles)
    errors = np.sort(np.maximum(low - cal["actual"], cal["actual"] - high))
    rank = int(np.ceil((len(errors) + 1) * LEVEL))
    if rank > len(errors):
        raise ValueError("The dataset is too small to calibrate a range.")
    bundle = {"model": models[best], "quantiles": quantiles, "adjust": float(errors[rank - 1])}

    ranges = np.array([_bounds(bundle, row) for row in test[FEATURES].to_dict("records")])
    inside = (test["actual"] >= ranges[:, 0]) & (test["actual"] <= ranges[:, 1])
    bundle["report"] = {
        "best_model": best, "rows": len(table), "test_rows": len(test), "models": scores,
        "latest_test_baseline_MAE": regression_metrics(test["actual"], test["latest"])["MAE"],
        "interval_level": LEVEL, "coverage": float(inside.mean()),
        "mean_width_out_of_100": float((ranges[:, 1] - ranges[:, 0]).mean() * 5),
        "units": "errors are on the dataset's 0-20 scale"}
    (root / "models").mkdir(parents=True, exist_ok=True)
    (root / "reports").mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, root / "models" / "subject_model.joblib")
    (root / "reports" / "subject_model_metrics.json").write_text(
        json.dumps(bundle["report"], indent=2), encoding="utf-8")
    return bundle["report"]


def _bounds(bundle: dict, row: dict) -> tuple:
    """Calibrated range on the 0-20 scale."""
    frame = pd.DataFrame([row])[FEATURES]
    low, high = (float(q.predict(frame)[0]) for q in bundle["quantiles"])
    low, high = sorted((low - bundle["adjust"], high + bundle["adjust"]))
    return max(0.0, low), min(20.0, high)


def ensure_model(root: Path = ROOT) -> dict:
    path = root / "models" / "subject_model.joblib"
    if not path.exists():
        train(load_records(), root)
    return joblib.load(path)


def predict(bundle: dict, average: float, trend: float, studytime: int) -> dict:
    """Marks are given and returned out of 100."""
    row = {"test_average": average / 5, "test_trend": trend / 5, "studytime": studytime}
    point = float(bundle["model"].predict(pd.DataFrame([row])[FEATURES])[0]) * 5
    low, high = _bounds(bundle, row)
    return {"point": min(100.0, max(0.0, point)), "range": (low * 5, high * 5)}
