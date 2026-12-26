"""Register, login and logout. Passwords and login tokens are stored only as hashes."""
import hashlib
import hmac
import secrets

from db import _connect


def init_auth():
    with _connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        conn.execute("""CREATE TABLE IF NOT EXISTS tokens (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")


def _password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000).hex()


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _new_login(conn, user_id, name, email):
    token = secrets.token_urlsafe(32)
    conn.execute("INSERT INTO tokens (token_hash, user_id) VALUES (%s, %s)", (_token_hash(token), user_id))
    return {"token": token, "user": {"id": user_id, "name": name, "email": email}}


def register(name, email, password):
    name, email = name.strip(), email.strip().lower()
    if not name or "@" not in email or len(password) < 6:
        raise ValueError("Enter your name, a valid email and a password of at least 6 characters.")
    salt = secrets.token_bytes(16)
    stored = salt.hex() + ":" + _password_hash(password, salt)
    with _connect() as conn:
        row = conn.execute("""INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)
            ON CONFLICT (email) DO NOTHING RETURNING id""", (name, email, stored)).fetchone()
        if not row:
            raise ValueError("This email is already registered.")
        return _new_login(conn, row[0], name, email)


def login(email, password):
    email = email.strip().lower()
    with _connect() as conn:
        row = conn.execute("SELECT id, name, password_hash FROM users WHERE email = %s", (email,)).fetchone()
        if row:
            salt, stored = row[2].split(":")
            if hmac.compare_digest(_password_hash(password, bytes.fromhex(salt)), stored):
                return _new_login(conn, row[0], row[1], email)
    raise ValueError("Wrong email or password.")


def user_for_token(token):
    with _connect() as conn:
        row = conn.execute("""SELECT u.id, u.name, u.email FROM tokens t JOIN users u ON u.id = t.user_id
            WHERE t.token_hash = %s AND t.created_at > now() - interval '7 days'""", (_token_hash(token),)).fetchone()
    return {"id": row[0], "name": row[1], "email": row[2]} if row else None


def logout(token):
    with _connect() as conn:
        conn.execute("DELETE FROM tokens WHERE token_hash = %s", (_token_hash(token),))
