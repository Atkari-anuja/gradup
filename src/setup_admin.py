"""Create or reset an admin account. Run with: python -m src.setup_admin"""
from getpass import getpass

from src.auth import AuthError, set_admin


def main() -> None:
    username = input("Admin username: ")
    password = getpass("Admin password (hidden while typing): ")
    if password != getpass("Confirm password: "):
        raise SystemExit("Passwords do not match.")
    try:
        set_admin(username, password)
    except AuthError as error:
        raise SystemExit(str(error))
    print("Admin account saved.")


if __name__ == "__main__":
    main()
