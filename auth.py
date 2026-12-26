"""Local sign-up and login. Passwords are stored as salted scrypt hashes.

By design, sensitive PII (PAN, mobile number, email) is NOT stored in this database.
"""
import hashlib
import hmac
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def _db_path() -> Path:
    """Keep the SQLite file outside the repo; fall back to temp dir if home isn't writable."""
    preferred = Path.home() / ".loanlens_users.db"
    try:
        preferred.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(preferred)):
            pass
        return preferred
    except OSError:
        return Path(tempfile.gettempdir()) / "loanlens_users.db"


DB = _db_path()


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB, hash BLOB)")
    return con


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)


def sign_up(name: str, password: str) -> str | None:
    """Create a user account. Returns an error message, or None on success."""
    clean_name = (name or "").strip().lower()
    clean_password = password or ""
    if len(clean_name) < 3 or len(clean_password) < 8:
        return "Use at least 3 characters for the username and 8 for the password."
    salt = os.urandom(16)
    try:
        with closing(_db()) as con, con:
            con.execute(
                "INSERT INTO users VALUES (?, ?, ?)",
                (clean_name, salt, _hash(clean_password, salt)),
            )
    except sqlite3.IntegrityError:
        return "That username is taken."
    return None


def check_login(name: str, password: str) -> bool:
    """Verify username and password using constant-time digest comparison."""
    clean_name = (name or "").strip().lower()
    if not clean_name or not password:
        return False
    with closing(_db()) as con:
        row = con.execute("SELECT salt, hash FROM users WHERE name = ?", (clean_name,)).fetchone()
    return bool(row) and hmac.compare_digest(row[1], _hash(password, row[0]))