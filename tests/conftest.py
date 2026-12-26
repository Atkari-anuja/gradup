"""Shared fixtures. Data here is synthetic and used only to test the code."""
import numpy as np
import pandas as pd
import pytest

from src.preprocessing import CATEGORICAL, NUMERIC, TARGET


@pytest.fixture
def synthetic_data():
    rng = np.random.default_rng(0)
    rows = 80
    data = {n: rng.integers(low, high + 1, rows) for n, (_, low, high, _) in NUMERIC.items()}
    data.update({n: rng.choice(options, rows) for n, (_, options) in CATEGORICAL.items()})
    data[TARGET] = rng.integers(0, 21, rows)
    return pd.DataFrame(data)
