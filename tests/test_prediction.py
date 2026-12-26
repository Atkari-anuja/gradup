import pytest

from src.predict import (default_student, load_model, performance_category,
                         predict_student, risk_level)
from src.train import train


def test_train_save_load_predict(synthetic_data, tmp_path):
    report = train(synthetic_data, tmp_path)
    model = load_model(tmp_path / "models" / "best_model.joblib")
    result = predict_student(default_student(), model)
    assert 0 <= result["grade"] <= 20
    assert report["best_model"] in report["models"]
    assert (tmp_path / "reports" / "model_metrics.json").exists()


@pytest.mark.parametrize("grade,category,risk", [
    (9.9, "Below pass mark", "High"), (10, "Satisfactory", "Medium"),
    (12, "Satisfactory", "Low"), (14, "Good", "Low"), (16, "Excellent", "Low")])
def test_thresholds(grade, category, risk):
    assert performance_category(grade) == category
    assert risk_level(grade) == risk


@pytest.mark.parametrize("field,value", [("age", 99), ("sex", "x"), ("absences", "many")])
def test_invalid_input(field, value):
    student = default_student() | {field: value}
    with pytest.raises(ValueError):
        predict_student(student, model=None)


def test_missing_model(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_model(tmp_path / "none.joblib")
