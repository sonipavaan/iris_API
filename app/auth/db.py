"""
Tiny SQLite database for the website: users, their API keys, sessions,
and usage logging. SQLite is enough here — no need for a heavier DB
for a handful of admin-created users.
"""

import sqlite3
import os

DB_PATH = os.getenv("IRIS_DB_PATH", "iris_website.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',   -- 'admin' or 'user'
            api_key TEXT UNIQUE NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            robot_access TEXT NOT NULL DEFAULT '',  -- comma-separated robot_ids, '' = none
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS usage_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            endpoint TEXT NOT NULL,
            timestamp TEXT NOT NULL DEFAULT (datetime('now'))
        );
        """
    )
    conn.commit()
    conn.close()
