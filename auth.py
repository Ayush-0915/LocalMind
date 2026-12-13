"""Local account storage and password verification for StudyBuddy."""
import hashlib
import hmac
import re
import secrets
import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

AUTH_DB = Path(__file__).parent / "data" / "accounts.sqlite3"
PASSWORD_ITERATIONS = 600_000
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 1024
_DUMMY_SALT = b"StudyBuddy unknown account salt"
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class Account:
    id: str
    email: str
    is_first_account: bool = False


class AccountAlreadyExistsError(ValueError):
    """Raised when an account already uses the submitted email address."""


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def account_chats_directory(chats_root: Path, account_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", account_id):
        raise ValueError("Invalid account identifier.")
    return chats_root / account_id


def initialize_auth_db(db_path: Path = AUTH_DB) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path, timeout=15)) as connection:
        with connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS users (
                       id TEXT PRIMARY KEY,
                       email TEXT NOT NULL UNIQUE,
                       password_salt BLOB NOT NULL,
                       password_hash BLOB NOT NULL,
                       created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                   )"""
            )


def create_account(email: str, password: str, db_path: Path = AUTH_DB) -> Account:
    normalized_email = normalize_email(email)
    if len(normalized_email) > 254 or not _EMAIL_PATTERN.fullmatch(normalized_email):
        raise ValueError("Enter a valid email address.")
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise ValueError(
            f"Password must be between {PASSWORD_MIN_LENGTH} and "
            f"{PASSWORD_MAX_LENGTH} characters."
        )

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    account_id = uuid.uuid4().hex
    initialize_auth_db(db_path)
    with closing(sqlite3.connect(db_path, timeout=15)) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            existing_accounts = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            cursor = connection.execute(
                """INSERT INTO users (id, email, password_salt, password_hash)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(email) DO NOTHING""",
                (account_id, normalized_email, salt, password_hash),
            )
            if cursor.rowcount == 0:
                raise AccountAlreadyExistsError("An account already uses this email address.")
    return Account(account_id, normalized_email, is_first_account=existing_accounts == 0)


def authenticate_user(email: str, password: str, db_path: Path = AUTH_DB) -> Account | None:
    normalized_email = normalize_email(email)
    initialize_auth_db(db_path)
    with closing(sqlite3.connect(db_path, timeout=15)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT id, email, password_salt, password_hash FROM users WHERE email = ?",
            (normalized_email,),
        ).fetchone()

    salt = bytes(row["password_salt"]) if row else _DUMMY_SALT
    expected_hash = bytes(row["password_hash"]) if row else b"\0" * 32
    actual_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    if row is None or not hmac.compare_digest(actual_hash, expected_hash):
        return None
    return Account(row["id"], row["email"])
