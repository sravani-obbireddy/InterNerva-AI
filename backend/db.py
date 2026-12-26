"""Saves interview sessions in PostgreSQL. Each session is stored as one JSON value."""
import os

import psycopg
from psycopg.types.json import Jsonb


def _connect():
    return psycopg.connect(host="localhost", port=5432, dbname="internerva", user="postgres",
                           password=os.environ.get("INTERNERVA_DB_PASSWORD", ""), connect_timeout=3)


def init_db():
    with _connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            seq BIGSERIAL,
            data JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        conn.execute("ALTER TABLE sessions ADD COLUMN IF NOT EXISTS user_id INTEGER")


def list_sessions(user_id=None):
    with _connect() as conn:
        rows = conn.execute("""SELECT data FROM sessions WHERE %s::int IS NULL OR user_id = %s::int
            ORDER BY seq DESC""", (user_id, user_id)).fetchall()
    return [row[0] for row in rows]


def save_session(session, user_id=None):
    with _connect() as conn:
        conn.execute("""INSERT INTO sessions (id, data, user_id) VALUES (%s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data
            WHERE sessions.user_id IS NOT DISTINCT FROM EXCLUDED.user_id""",
                     (str(session["id"]), Jsonb(session), user_id))


def delete_session(session_id, user_id=None):
    with _connect() as conn:
        conn.execute("DELETE FROM sessions WHERE id = %s AND (%s::int IS NULL OR user_id = %s::int)",
                     (str(session_id), user_id, user_id))


def clear_sessions(user_id=None):
    with _connect() as conn:
        conn.execute("DELETE FROM sessions WHERE %s::int IS NULL OR user_id = %s::int", (user_id, user_id))


def claim_old_sessions(user_id):
    with _connect() as conn:
        conn.execute("UPDATE sessions SET user_id = %s WHERE user_id IS NULL", (user_id,))
