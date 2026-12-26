"""Local sign-up and login. Passwords are stored as salted hashes."""
import hashlib
import hmac
import os
import sqlite3
from contextlib import closing
from pathlib import Path

DB = Path.home() / ".loanlens_users.db"  # outside the repo, so never committed


def _db():
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt BLOB, hash BLOB)")
    return con


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def sign_up(name, password):
    """Returns an error message, or None on success."""
    name = name.strip().lower()
    if len(name) < 3 or len(password) < 8:
        return "Use at least 3 characters for the username and 8 for the password."
    salt = os.urandom(16)
    try:
        with closing(_db()) as con, con:
            con.execute("INSERT INTO users VALUES (?,?,?)", (name, salt, _hash(password, salt)))
    except sqlite3.IntegrityError:
        return "That username is taken."


def check_login(name, password):
    with closing(_db()) as con:
        row = con.execute("SELECT salt, hash FROM users WHERE name=?",
                          (name.strip().lower(),)).fetchone()
    return bool(row) and hmac.compare_digest(row[1], _hash(password, row[0]))
