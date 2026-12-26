"""Input schema, feature engineering and the preprocessing transformer."""
import pandas as pd
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

TARGET = "G3"
YES_NO = ["no", "yes"]
JOBS = ["teacher", "health", "services", "at_home", "other"]

# column: (label, minimum, maximum, default)
NUMERIC = {
    "age": ("Age", 15, 22, 17),
    "Medu": ("Mother's education (0 none, 4 higher)", 0, 4, 2),
    "Fedu": ("Father's education (0 none, 4 higher)", 0, 4, 2),
    "traveltime": ("Travel time (1 <15 min, 4 >1 h)", 1, 4, 1),
    "studytime": ("Weekly study (1 <2 h, 4 >10 h)", 1, 4, 2),
    "failures": ("Past class failures", 0, 4, 0),
    "famrel": ("Family relationship (1-5)", 1, 5, 4),
    "freetime": ("Free time (1-5)", 1, 5, 3),
    "goout": ("Going out (1-5)", 1, 5, 3),
    "Dalc": ("Workday alcohol use (1-5)", 1, 5, 1),
    "Walc": ("Weekend alcohol use (1-5)", 1, 5, 2),
    "health": ("Health (1-5)", 1, 5, 4),
    "absences": ("School absences", 0, 93, 4),
}
# column: (label, allowed values)
CATEGORICAL = {
    "school": ("School", ["GP", "MS"]),
    "sex": ("Sex", ["F", "M"]),
    "address": ("Address (urban/rural)", ["U", "R"]),
    "famsize": ("Family size (>3 or <=3)", ["GT3", "LE3"]),
    "Pstatus": ("Parents together or apart", ["T", "A"]),
    "Mjob": ("Mother's job", JOBS),
    "Fjob": ("Father's job", JOBS),
    "reason": ("Reason for choosing school", ["course", "home", "reputation", "other"]),
    "guardian": ("Guardian", ["mother", "father", "other"]),
    "schoolsup": ("Extra school support", YES_NO),
    "famsup": ("Family educational support", YES_NO),
    "paid": ("Paid maths classes", YES_NO),
    "activities": ("Extracurricular activities", YES_NO),
    "nursery": ("Attended nursery", YES_NO),
    "higher": ("Wants higher education", YES_NO),
    "internet": ("Internet at home", YES_NO),
    "romantic": ("In a relationship", YES_NO),
}
# G1 and G2 are deliberately absent.
FEATURES = list(NUMERIC) + list(CATEGORICAL)


def add_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Add row-wise engineered features (no statistics learned, so no leakage)."""
    out = frame.copy()
    out["parent_edu"] = (out["Medu"] + out["Fedu"]) / 2
    out["total_alcohol"] = out["Dalc"] + out["Walc"]
    out["support_count"] = (out[["schoolsup", "famsup", "paid"]] == "yes").sum(axis=1)
    return out


def build_preprocessor() -> Pipeline:
    """Feature engineering, then imputation, scaling and one-hot encoding."""
    numeric = Pipeline([("impute", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler())])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    columns = ColumnTransformer([
        ("num", numeric, make_column_selector(dtype_include="number")),
        ("cat", categorical, make_column_selector(dtype_exclude="number")),
    ])
    return Pipeline([("engineer", FunctionTransformer(add_features)), ("columns", columns)])
