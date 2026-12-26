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


def list_sessions():
    with _connect() as conn:
        rows = conn.execute("SELECT data FROM sessions ORDER BY seq DESC").fetchall()
    return [row[0] for row in rows]


def save_session(session):
    with _connect() as conn:
        conn.execute("""INSERT INTO sessions (id, data) VALUES (%s, %s)
            ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data""", (str(session["id"]), Jsonb(session)))


def delete_session(session_id):
    with _connect() as conn:
        conn.execute("DELETE FROM sessions WHERE id = %s", (str(session_id),))


def clear_sessions():
    with _connect() as conn:
        conn.execute("DELETE FROM sessions")
