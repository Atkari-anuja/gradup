"""Student-side profile, target goal and profile picture."""
import io
import json

from PIL import Image

from src.database import connect
from src.student_service import get_profile, missing_fields

QUALIFICATIONS = ["10th", "12th", "Graduation", "PhD"]
PARENT_FIELDS = {"mother_qualification": "Mother's qualification",
                 "father_qualification": "Father's qualification"}
TEXT_FIELDS = {"institution": "School/College", "class_year": "Class/Year"}


def load_profile(user_id: int) -> dict:
    """Stored profile. Completed profiles from the earlier version stay complete."""
    data = get_profile(user_id)
    if not data.get("setup_complete") and data and not missing_fields(data):
        for field, source in (("mother_qualification", "Medu"),
                              ("father_qualification", "Fedu")):
            code = data[source]
            data.setdefault(field, "Graduation" if code >= 4 else "12th" if code == 3 else "10th")
        data["setup_complete"] = True
    return data


def _store(user_id: int, data: dict) -> None:
    with connect() as db:
        db.execute("INSERT INTO profiles(user_id, data) VALUES(?,?) "
                   "ON CONFLICT(user_id) DO UPDATE SET data=excluded.data",
                   (user_id, json.dumps(data)))


def save_details(user_id: int, institution: str, class_year: str,
                 mother_qualification: str, father_qualification: str, internet: str) -> None:
    values = {"institution": (institution or "").strip(),
              "class_year": (class_year or "").strip()}
    for field, value in values.items():
        if not 1 <= len(value) <= 100:
            raise ValueError(f"Enter {TEXT_FIELDS[field]} (up to 100 characters).")
    parents = {"mother_qualification": mother_qualification,
               "father_qualification": father_qualification}
    for field, value in parents.items():
        if value not in QUALIFICATIONS:
            raise ValueError(f"Choose your {PARENT_FIELDS[field].lower()}.")
    if internet not in ("yes", "no"):
        raise ValueError("Say whether you have internet access.")
    data = load_profile(user_id) | values | parents | {"internet": internet,
                                                       "setup_complete": True}
    data.pop("parent_jobs", None)
    data.pop("parent_qualification", None)
    _store(user_id, data)


def save_target(user_id: int, target: float) -> None:
    if target is None or not 0 < target <= 10:
        raise ValueError("Set a target goal above 0 and up to 10.")
    _store(user_id, load_profile(user_id) | {"target_goal": float(target)})


def save_avatar(user_id: int, content: bytes) -> None:
    """Validate, shrink and store a profile picture."""
    if len(content) > 2_000_000:
        raise ValueError("Choose a picture smaller than 2 MB.")
    try:
        image = Image.open(io.BytesIO(content)).convert("RGB")
    except (OSError, Image.DecompressionBombError):
        raise ValueError("That file is not a readable image.") from None
    image.thumbnail((256, 256))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    with connect() as db:
        db.execute("INSERT INTO avatars(user_id, image) VALUES(?,?) "
                   "ON CONFLICT(user_id) DO UPDATE SET image=excluded.image",
                   (user_id, buffer.getvalue()))


def get_avatar(user_id: int):
    with connect() as db:
        row = db.execute("SELECT image FROM avatars WHERE user_id=?", (user_id,)).fetchone()
    return row["image"] if row else None


def get_email(user_id: int) -> str:
    with connect() as db:
        return db.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()["email"]
