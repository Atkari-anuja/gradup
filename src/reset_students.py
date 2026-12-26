"""Delete every student account and its data: python -m src.reset_students"""
import os
import sqlite3
from datetime import datetime
from pathlib import Path

from src.database import ROOT, connect


def reset_students() -> tuple:
    """Back up the database, then remove all students. Admin accounts are kept."""
    path = Path(os.environ.get("GRADUP_DB", ROOT / "data" / "gradup.db"))
    backup = path.with_name(f"backup-{datetime.now():%Y%m%d-%H%M%S}.db")
    with connect() as db:
        copy = sqlite3.connect(backup)
        db.backup(copy)
        copy.close()
        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        db.execute("DELETE FROM users")  # related records are removed by cascade
    return count, backup


def main() -> None:
    print("This deletes ALL student accounts, profiles, subjects, tasks and predictions.")
    if input("Type DELETE to continue: ") != "DELETE":
        raise SystemExit("Nothing was changed.")
    count, backup = reset_students()
    print(f"Removed {count} student accounts. Backup saved to {backup}")


if __name__ == "__main__":
    main()
