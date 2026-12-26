"""Regression metrics and model explainability."""
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def regression_metrics(actual, predicted) -> dict:
    """Return MAE, MSE, RMSE and R2."""
    mse = mean_squared_error(actual, predicted)
    return {"MAE": float(mean_absolute_error(actual, predicted)), "MSE": float(mse),
            "RMSE": float(np.sqrt(mse)), "R2": float(r2_score(actual, predicted))}


def feature_importance(model, features: pd.DataFrame, target) -> pd.DataFrame:
    """Permutation importance per input column; works for every model type."""
    result = permutation_importance(
        model, features, target, n_repeats=15, random_state=42,
        scoring="neg_root_mean_squared_error")
    table = pd.DataFrame({"feature": features.columns,
                          "importance": result.importances_mean,
                          "std": result.importances_std})
    return table.sort_values("importance", ascending=False, ignore_index=True)
