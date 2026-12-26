"""Train, compare and save models. Run with: python -m src.train"""
import argparse
import json
from pathlib import Path

import joblib
import matplotlib
import pandas as pd
import sklearn
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from src import data_loader, visualization as viz
from src.evaluate import feature_importance, regression_metrics
from src.preprocessing import FEATURES, TARGET, build_preprocessor

SEED = 42
ROOT = data_loader.ROOT
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"


def candidate_models() -> dict:
    """Models to compare. The mean baseline is a reference, never selected."""
    return {
        "Baseline (mean)": DummyRegressor(),
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(max_depth=4, min_samples_leaf=8, random_state=SEED),
        "Random Forest": RandomForestRegressor(n_estimators=300, min_samples_leaf=3,
                                               max_features=0.5, random_state=SEED),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100, learning_rate=0.05, max_depth=2, random_state=SEED),
    }


def results_table(report: dict) -> str:
    """Markdown table of the measured results."""
    lines = ["| Model | CV RMSE | CV MAE | CV R² | Test MAE | Test MSE | Test RMSE | Test R² |",
             "|---|---|---|---|---|---|---|---|"]
    for name, m in report["models"].items():
        cv, test = m["cv"], m["test"]
        lines.append(f"| {name} | {cv['RMSE']:.3f} ± {cv['RMSE_std']:.3f} | {cv['MAE']:.3f} | "
                     f"{cv['R2']:.3f} | {test['MAE']:.3f} | {test['MSE']:.3f} | "
                     f"{test['RMSE']:.3f} | {test['R2']:.3f} |")
    lines.append(f"\nSelected by cross-validated RMSE: **{report['best_model']}** "
                 f"({report['n_train']} training rows, {report['n_test']} test rows).")
    return "\n".join(lines)


def update_readme(report: dict, readme: Path) -> None:
    """Replace the README results block with measured values."""
    if not readme.exists():
        return
    text = readme.read_text(encoding="utf-8")
    if START in text and END in text:
        head, rest = text.split(START, 1)
        tail = rest.split(END, 1)[1]
        readme.write_text(f"{head}{START}\n{results_table(report)}\n{END}{tail}", encoding="utf-8")


def train(data: pd.DataFrame, output_root: Path = ROOT) -> dict:
    """Cross-validate on the training split, pick the best, evaluate and save."""
    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], data[TARGET], test_size=0.2, random_state=SEED)
    folds = KFold(n_splits=5, shuffle=True, random_state=SEED)
    scoring = {"RMSE": "neg_root_mean_squared_error",
               "MAE": "neg_mean_absolute_error", "R2": "r2"}
    results, fitted = {}, {}
    for name, estimator in candidate_models().items():
        pipeline = Pipeline([("prep", build_preprocessor()), ("model", estimator)])
        scores = cross_validate(pipeline, x_train, y_train, cv=folds, scoring=scoring)
        fitted[name] = pipeline.fit(x_train, y_train)
        results[name] = {
            "cv": {"RMSE": float(-scores["test_RMSE"].mean()),
                   "RMSE_std": float(scores["test_RMSE"].std()),
                   "MAE": float(-scores["test_MAE"].mean()),
                   "R2": float(scores["test_R2"].mean())},
            "test": regression_metrics(y_test, pipeline.predict(x_test)),
        }
    best = min((n for n in results if not n.startswith("Baseline")),
               key=lambda n: results[n]["cv"]["RMSE"])
    report = {"best_model": best, "n_train": len(x_train), "n_test": len(x_test),
              "seed": SEED, "sklearn_version": sklearn.__version__, "models": results}

    reports, figures = output_root / "reports", output_root / "reports" / "figures"
    (output_root / "models").mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    importance = feature_importance(fitted[best], x_test, y_test)
    importance.to_csv(reports / "feature_importance.csv", index=False)
    plots = {
        "grade_distribution": viz.grade_distribution(data),
        "correlations": viz.correlation_heatmap(data),
        "grade_by_group": viz.grade_by_group(data),
        "predicted_vs_actual": viz.predicted_vs_actual(y_test, fitted[best].predict(x_test)),
        "feature_importance": viz.importance_chart(importance),
    }
    for name, figure in plots.items():
        viz.save_figure(figure, figures / f"{name}.png")
    joblib.dump(fitted[best], output_root / "models" / "best_model.joblib")
    (reports / "model_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    update_readme(report, output_root / "README.md")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=data_loader.RAW_PATH)
    path = parser.parse_args().data
    matplotlib.use("Agg")
    try:
        if path == data_loader.RAW_PATH and not path.exists():
            print("Downloading dataset from UCI...")
            data_loader.download_dataset(path)
        data = data_loader.load_data(path)
    except (RuntimeError, FileNotFoundError, ValueError) as error:
        raise SystemExit(f"Error: {error}")
    data_loader.CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(data_loader.CLEAN_PATH, index=False)
    print(results_table(train(data)))


if __name__ == "__main__":
    main()
