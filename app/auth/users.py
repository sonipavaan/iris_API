"""
User management: create/authenticate users, generate API keys and
session tokens, log usage. Passwords are hashed with salted SHA-256
via hashlib (stdlib only — no extra dependency needed for a project
this size). Never store or return plain-text passwords.
"""

import hashlib
import secrets
from app.auth.db import get_conn


def _hash_password(password: str, salt: str) -> str:
    return hashlib.sha256((salt + password).encode()).hexdigest()


def create_user(username: str, password: str, role: str = "user", robot_access: str = "") -> dict:
    salt = secrets.token_hex(16)
    pw_hash = f"{salt}${_hash_password(password, salt)}"
    api_key = "irisr_" + secrets.token_urlsafe(24)

    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, role, api_key, robot_access) VALUES (?, ?, ?, ?, ?)",
            (username, pw_hash, role, api_key, robot_access),
        )
        conn.commit()
        user_id = cur.lastrowid
    finally:
        conn.close()

    return {"id": user_id, "username": username, "role": role, "api_key": api_key}


def verify_password(username: str, password: str) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if not row:
        return None

    salt, stored_hash = row["password_hash"].split("$")
    if _hash_password(password, salt) != stored_hash:
        return None
    if not row["active"]:
        return None

    return dict(row)


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn = get_conn()
    conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    conn.commit()
    conn.close()
    return token


def get_user_by_session(token: str) -> dict | None:
    conn = get_conn()
    row = conn.execute(
        """
        SELECT users.* FROM sessions
        JOIN users ON users.id = sessions.user_id
        WHERE sessions.token = ?
        """,
        (token,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_api_key(api_key: str) -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE api_key = ? AND active = 1", (api_key,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_users() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT id, username, role, active, robot_access, created_at FROM users").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_user_active(user_id: int, active: bool):
    conn = get_conn()
    conn.execute("UPDATE users SET active = ? WHERE id = ?", (1 if active else 0, user_id))
    conn.commit()
    conn.close()


def log_usage(user_id: int | None, endpoint: str):
    conn = get_conn()
    conn.execute("INSERT INTO usage_log (user_id, endpoint) VALUES (?, ?)", (user_id, endpoint))
    conn.commit()
    conn.close()


def usage_count(user_id: int) -> int:
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as c FROM usage_log WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return row["c"]


def ensure_default_admin(username: str, password: str):
    """Create the first admin account if no users exist yet."""
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
    conn.close()
    if count == 0:
        create_user(username, password, role="admin", robot_access="*")
