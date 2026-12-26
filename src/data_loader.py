"""Download, load and clean the UCI Student Performance (maths) dataset."""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from src.preprocessing import FEATURES, TARGET

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "student-mat.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "student-mat-clean.csv"
DATA_URL = "https://archive.ics.uci.edu/static/public/320/student+performance.zip"


def _find_member(archive: zipfile.ZipFile, name: str):
    """Return the bytes of `name`, searching nested zip files too."""
    for member in archive.namelist():
        if member.endswith(name):
            return archive.read(member)
        if member.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(archive.read(member))) as inner:
                found = _find_member(inner, name)
            if found is not None:
                return found
    return None


def download_dataset(path: Path = RAW_PATH) -> Path:
    """Fetch student-mat.csv from the UCI repository."""
    try:
        with urllib.request.urlopen(DATA_URL, timeout=60) as response:
            payload = response.read()
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            content = _find_member(archive, "student-mat.csv")
    except (OSError, zipfile.BadZipFile) as error:
        raise RuntimeError(
            f"Download failed ({error}). Get the zip from "
            "https://archive.ics.uci.edu/dataset/320/student+performance "
            f"and copy student-mat.csv to {path}."
        ) from error
    if content is None:
        raise RuntimeError("student-mat.csv was not found in the downloaded archive.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def clean_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate columns, tidy text, and drop duplicates and invalid targets."""
    missing = [c for c in FEATURES + [TARGET] if c not in frame.columns]
    if missing:
        raise ValueError(f"Dataset is missing columns: {missing}")
    frame = frame.copy()
    for column in frame.select_dtypes(exclude="number").columns:
        frame[column] = frame[column].str.strip()
    frame[TARGET] = pd.to_numeric(frame[TARGET], errors="coerce")
    frame = frame.drop_duplicates()
    frame = frame[frame[TARGET].between(0, 20)]
    if frame.empty:
        raise ValueError("No valid rows remain after cleaning.")
    return frame.reset_index(drop=True)


def load_data(path: Path = RAW_PATH) -> pd.DataFrame:
    """Read the semicolon- or comma-separated CSV and return cleaned data."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}. Run `python -m src.train`.")
    return clean_data(pd.read_csv(path, sep=None, engine="python"))
