"""Per-student task list. Every statement is restricted to the owner."""
from src.database import connect


def add_task(user_id: int, title: str) -> None:
    title = title.strip()
    if not 1 <= len(title) <= 200:
        raise ValueError("Type a task (up to 200 characters).")
    with connect() as db:
        db.execute("INSERT INTO tasks(user_id, title) VALUES(?,?)", (user_id, title))


def list_tasks(user_id: int) -> list:
    with connect() as db:
        rows = db.execute("SELECT id, title, done FROM tasks WHERE user_id=? ORDER BY id",
                          (user_id,)).fetchall()
    return [dict(row) for row in rows]


def set_done(user_id: int, task_id: int, done: bool) -> None:
    with connect() as db:
        db.execute("UPDATE tasks SET done=? WHERE id=? AND user_id=?",
                   (int(done), task_id, user_id))


def delete_task(user_id: int, task_id: int) -> None:
    with connect() as db:
        db.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, user_id))
