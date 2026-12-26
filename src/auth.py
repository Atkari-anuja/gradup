"""Signup, login and admin setup with salted scrypt password hashes."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time

from src.database import connect

EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
MAX_ATTEMPTS, LOCK_SECONDS, MIN_PASSWORD = 5, 300, 8


class AuthError(ValueError):
    """A message that is safe to show to the person signing in."""


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def signup(name: str, email: str, password: str, confirm: str) -> dict:
    name, email = name.strip(), email.strip().lower()
    if not 2 <= len(name) <= 80:
        raise AuthError("Enter your full name (2 to 80 characters).")
    if not EMAIL.match(email):
        raise AuthError("Enter a valid email address.")
    if len(password) < MIN_PASSWORD:
        raise AuthError(f"Use at least {MIN_PASSWORD} characters for your password.")
    if password != confirm:
        raise AuthError("The passwords do not match.")
    try:
        with connect() as db:
            cursor = db.execute("INSERT INTO users(name, email, password_hash) VALUES(?,?,?)",
                                (name, email, hash_password(password)))
    except sqlite3.IntegrityError:
        raise AuthError("An account with this email already exists. Log in instead.") from None
    return {"id": cursor.lastrowid, "name": name}


def _authenticate(table: str, column: str, value: str, password: str):
    """Check credentials, locking the account briefly after repeated failures."""
    failure = AuthError("Incorrect login details.")
    with connect() as db:
        row = db.execute(f"SELECT * FROM {table} WHERE {column}=?", (value,)).fetchone()
        if row is None:
            raise failure
        if row["locked_until"] > time.time():
            raise AuthError("Too many attempts. Try again in a few minutes.")
        ok = verify_password(password, row["password_hash"])
        attempts = 0 if ok else row["failed_attempts"] + 1
        locked = time.time() + LOCK_SECONDS if attempts >= MAX_ATTEMPTS else 0
        db.execute(f"UPDATE {table} SET failed_attempts=?, locked_until=? WHERE id=?",
                   (0 if locked else attempts, locked, row["id"]))
    if not ok:  # raised after the block so the attempt count is committed
        raise failure
    return row


def login(email: str, password: str) -> dict:
    row = _authenticate("users", "email", email.strip().lower(), password)
    return {"id": row["id"], "name": row["name"]}


def set_admin(username: str, password: str) -> None:
    """Create an admin, or reset that admin's password."""
    username = username.strip()
    if not username or len(password) < MIN_PASSWORD:
        raise AuthError(f"Provide a username and a password of {MIN_PASSWORD}+ characters.")
    with connect() as db:
        db.execute(
            "INSERT INTO admins(username, password_hash) VALUES(?,?) ON CONFLICT(username) "
            "DO UPDATE SET password_hash=excluded.password_hash, failed_attempts=0, locked_until=0",
            (username, hash_password(password)))


def bootstrap_admin() -> bool:
    """Create the first admin from environment variables; report if any admin exists."""
    with connect() as db:
        exists = db.execute("SELECT 1 FROM admins").fetchone() is not None
    username, password = os.environ.get("ADMIN_USERNAME"), os.environ.get("ADMIN_PASSWORD")
    if not exists and username and password:
        set_admin(username, password)
        return True
    return exists


def sync_admin(username: str, password_hash: str) -> None:
    """Make the configured secret the only admin account, keeping lockout counts."""
    with connect() as db:
        db.execute("INSERT INTO admins(username, password_hash) VALUES(?,?) "
                   "ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash",
                   (username, password_hash))
        db.execute("DELETE FROM admins WHERE username != ?", (username,))


def admin_login(username: str, password: str) -> str:
    return _authenticate("admins", "username", username.strip(), password)["username"]
