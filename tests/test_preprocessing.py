import numpy as np
import pytest

from src.data_loader import clean_data, load_data
from src.preprocessing import FEATURES, add_features, build_preprocessor


def test_previous_grades_are_excluded():
    assert not {"G1", "G2", "G3"} & set(FEATURES)


def test_engineered_features(synthetic_data):
    result = add_features(synthetic_data)
    assert (result["total_alcohol"] == result["Dalc"] + result["Walc"]).all()
    assert result["support_count"].between(0, 3).all()
    assert "parent_edu" not in synthetic_data


def test_preprocessor_handles_missing_and_unknown(synthetic_data):
    features = synthetic_data[FEATURES]
    preprocessor = build_preprocessor().fit(features)
    changed = features.head(3).copy()
    changed["age"] = np.nan
    changed["Mjob"] = "astronaut"
    assert np.isfinite(preprocessor.transform(changed)).all()


def test_cleaning_drops_bad_rows(synthetic_data):
    synthetic_data.loc[0, "G3"] = 99
    assert len(clean_data(synthetic_data)) == len(synthetic_data) - 1


def test_missing_column_and_file(synthetic_data, tmp_path):
    with pytest.raises(ValueError):
        clean_data(synthetic_data.drop(columns="age"))
    with pytest.raises(FileNotFoundError):
        load_data(tmp_path / "none.csv")


def test_reads_semicolon_csv(synthetic_data, tmp_path):
    path = tmp_path / "data.csv"
    synthetic_data.to_csv(path, sep=";", index=False)
    assert len(load_data(path)) == len(synthetic_data)
