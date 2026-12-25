import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


PASSWORD_ITERATIONS = 310_000
SESSION_DAYS = 7
EMAIL_PATTERN = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,63}$")


class AccountError(ValueError):
    pass


class AuthenticationError(AccountError):
    pass


class QuotaExceeded(AccountError):
    pass


@contextmanager
def _connect(database_path):
    connection = sqlite3.connect(database_path, timeout=15, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    try:
        yield connection
    finally:
        connection.close()


def initialize_database(database_path):
    path = Path(database_path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        if path.is_symlink():
            raise RuntimeError("La base de datos no puede ser un enlace simbólico")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(path, flags, 0o600)
        try:
            if hasattr(os, "fchmod"):
                os.fchmod(descriptor, 0o600)
            else:
                os.chmod(path, 0o600)
        finally:
            os.close(descriptor)
    except OSError as exc:
        raise RuntimeError("No se pudo crear o proteger la base de datos de Aylin") from exc

    with _connect(path) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                csrf_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS sessions_account_id ON sessions(account_id);
            CREATE TABLE IF NOT EXISTS subscriptions (
                account_id TEXT PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
                status TEXT NOT NULL CHECK(status IN ('pending', 'active', 'suspended')),
                paid_until TEXT,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS monthly_usage (
                account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                period TEXT NOT NULL,
                messages INTEGER NOT NULL DEFAULT 0 CHECK(messages >= 0),
                PRIMARY KEY(account_id, period)
            );
            CREATE TABLE IF NOT EXISTS billing_events (
                id TEXT PRIMARY KEY,
                account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                action TEXT NOT NULL,
                reference TEXT,
                paid_until TEXT,
                created_at TEXT NOT NULL
            );
            """
        )


def _now():
    return datetime.now(timezone.utc)


def _timestamp(value=None):
    return (value or _now()).replace(microsecond=0).isoformat()


def _validate_email(email):
    if not isinstance(email, str):
        raise AccountError("Introduce un correo válido.")
    normalized = email.strip().lower()
    if len(normalized) > 254 or not EMAIL_PATTERN.fullmatch(normalized):
        raise AccountError("Introduce un correo válido.")
    return normalized


def _password_bytes(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 128 or "\x00" in password:
        raise AccountError("La contraseña debe tener entre 12 y 128 caracteres.")
    return password.encode("utf-8")


def _derive_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", _password_bytes(password), salt, PASSWORD_ITERATIONS, dklen=32
    )


def _csrf_for_session_token(token):
    return hmac.new(
        token.encode("ascii"), b"aylin-csrf-v1", hashlib.sha256
    ).hexdigest()


def create_account(database_path, email, password):
    normalized = _validate_email(email)
    salt = secrets.token_bytes(16)
    password_hash = _derive_password(password, salt)
    account_id = str(uuid.uuid4())
    timestamp = _timestamp()
    try:
        with _connect(database_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT INTO accounts (id, email, password_salt, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (account_id, normalized, salt, password_hash, timestamp),
            )
            connection.execute(
                "INSERT INTO subscriptions (account_id, status, updated_at) VALUES (?, 'pending', ?)",
                (account_id, timestamp),
            )
            connection.commit()
    except sqlite3.IntegrityError as exc:
        raise AccountError("Ya existe una cuenta con ese correo.") from exc
    return account_id


def create_session(database_path, email, password):
    try:
        normalized = _validate_email(email)
    except AccountError as exc:
        raise AuthenticationError("Correo o contraseña incorrectos.") from exc
    with _connect(database_path) as connection:
        account = connection.execute(
            "SELECT id, password_salt, password_hash FROM accounts WHERE email = ?",
            (normalized,),
        ).fetchone()
    if account is None:
        try:
            _derive_password(password, b"aylin-missing-account-salt")
        except AccountError:
            pass
        raise AuthenticationError("Correo o contraseña incorrectos.")
    try:
        submitted_hash = _derive_password(password, account["password_salt"])
    except AccountError as exc:
        raise AuthenticationError("Correo o contraseña incorrectos.") from exc
    if not hmac.compare_digest(submitted_hash, account["password_hash"]):
        raise AuthenticationError("Correo o contraseña incorrectos.")

    token = secrets.token_urlsafe(32)
    csrf_token = _csrf_for_session_token(token)
    now = _now()
    expires_at = _timestamp(now + timedelta(days=SESSION_DAYS))
    with _connect(database_path) as connection:
        connection.execute(
            "DELETE FROM sessions WHERE expires_at <= ?", (_timestamp(now),)
        )
        connection.execute(
            """
            INSERT INTO sessions (token_hash, account_id, csrf_hash, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                hashlib.sha256(token.encode("ascii")).hexdigest(),
                account["id"],
                hashlib.sha256(csrf_token.encode("ascii")).hexdigest(),
                expires_at,
                _timestamp(now),
            ),
        )
    return token, csrf_token


def get_session(database_path, token):
    if not isinstance(token, str) or len(token) > 128:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = _timestamp()
    with _connect(database_path) as connection:
        connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
        row = connection.execute(
            """
            SELECT a.id, a.email, s.csrf_hash,
                   sub.status AS subscription_status, sub.paid_until
            FROM sessions AS s
            JOIN accounts AS a ON a.id = s.account_id
            JOIN subscriptions AS sub ON sub.account_id = a.id
            WHERE s.token_hash = ? AND s.expires_at > ?
            """,
            (token_hash, now),
        ).fetchone()
    if row is None:
        return None
    return dict(row)


def csrf_token_for_session(database_path, token):
    if not isinstance(token, str) or len(token) > 128:
        return None
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    csrf_token = _csrf_for_session_token(token)
    with _connect(database_path) as connection:
        row = connection.execute(
            "SELECT csrf_hash FROM sessions WHERE token_hash = ? AND expires_at > ?",
            (token_hash, _timestamp()),
        ).fetchone()
    if row is None or not hmac.compare_digest(
        row["csrf_hash"], hashlib.sha256(csrf_token.encode("ascii")).hexdigest()
    ):
        return None
    return csrf_token


def verify_csrf(session, csrf_token):
    if not isinstance(csrf_token, str) or len(csrf_token) > 128:
        return False
    submitted_hash = hashlib.sha256(csrf_token.encode("utf-8")).hexdigest()
    return hmac.compare_digest(submitted_hash, session["csrf_hash"])


def delete_session(database_path, token):
    if not isinstance(token, str) or len(token) > 128:
        return
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with _connect(database_path) as connection:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def account_status(session):
    if session["subscription_status"] == "suspended":
        return "suspended"
    if session["subscription_status"] != "active":
        return session["subscription_status"]
    if not session["paid_until"] or session["paid_until"] < date.today().isoformat():
        return "expired"
    return "active"


def usage(database_path, account_id, monthly_limit):
    period = date.today().strftime("%Y-%m")
    with _connect(database_path) as connection:
        row = connection.execute(
            "SELECT messages FROM monthly_usage WHERE account_id = ? AND period = ?",
            (account_id, period),
        ).fetchone()
    used = row["messages"] if row else 0
    return {"period": period, "used": used, "limit": monthly_limit, "remaining": max(0, monthly_limit - used)}


def reserve_message(database_path, account_id, monthly_limit):
    period = date.today().strftime("%Y-%m")
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT messages FROM monthly_usage WHERE account_id = ? AND period = ?",
            (account_id, period),
        ).fetchone()
        used = row["messages"] if row else 0
        if used >= monthly_limit:
            connection.rollback()
            raise QuotaExceeded("Has alcanzado el límite mensual de mensajes de tu plan.")
        if row:
            connection.execute(
                "UPDATE monthly_usage SET messages = messages + 1 WHERE account_id = ? AND period = ?",
                (account_id, period),
            )
        else:
            connection.execute(
                "INSERT INTO monthly_usage (account_id, period, messages) VALUES (?, ?, 1)",
                (account_id, period),
            )
        connection.commit()
    return period


def release_message(database_path, account_id, period):
    with _connect(database_path) as connection:
        connection.execute(
            """
            UPDATE monthly_usage SET messages = messages - 1
            WHERE account_id = ? AND period = ? AND messages > 0
            """,
            (account_id, period),
        )


def set_subscription(database_path, email, days, reference=None):
    normalized = _validate_email(email)
    if not isinstance(days, int) or days < 1 or days > 366:
        raise AccountError("Los días deben estar entre 1 y 366.")
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        account = connection.execute(
            "SELECT id FROM accounts WHERE email = ?", (normalized,)
        ).fetchone()
        if account is None:
            connection.rollback()
            raise AccountError("No existe una cuenta con ese correo.")
        previous = connection.execute(
            "SELECT paid_until FROM subscriptions WHERE account_id = ?",
            (account["id"],),
        ).fetchone()["paid_until"]
        today = date.today()
        base = date.fromisoformat(previous) if previous and date.fromisoformat(previous) > today else today
        paid_until = (base + timedelta(days=days)).isoformat()
        timestamp = _timestamp()
        connection.execute(
            """
            UPDATE subscriptions SET status = 'active', paid_until = ?, updated_at = ?
            WHERE account_id = ?
            """,
            (paid_until, timestamp, account["id"]),
        )
        connection.execute(
            """
            INSERT INTO billing_events (id, account_id, action, reference, paid_until, created_at)
            VALUES (?, ?, 'manual_activation', ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                account["id"],
                (reference or "").strip()[:120] or None,
                paid_until,
                timestamp,
            ),
        )
        connection.commit()
    return paid_until


def suspend_account(database_path, email, reference=None):
    normalized = _validate_email(email)
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        account = connection.execute(
            "SELECT id FROM accounts WHERE email = ?", (normalized,)
        ).fetchone()
        if account is None:
            connection.rollback()
            raise AccountError("No existe una cuenta con ese correo.")
        timestamp = _timestamp()
        connection.execute(
            "UPDATE subscriptions SET status = 'suspended', updated_at = ? WHERE account_id = ?",
            (timestamp, account["id"]),
        )
        connection.execute(
            """
            INSERT INTO billing_events (id, account_id, action, reference, created_at)
            VALUES (?, ?, 'suspension', ?, ?)
            """,
            (str(uuid.uuid4()), account["id"], (reference or "").strip()[:120] or None, timestamp),
        )
        connection.commit()


def delete_account(database_path, email):
    normalized = _validate_email(email)
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute("DELETE FROM accounts WHERE email = ?", (normalized,))
        if cursor.rowcount != 1:
            connection.rollback()
            raise AccountError("No existe una cuenta con ese correo.")
        connection.commit()


def reset_password(database_path, email, password):
    normalized = _validate_email(email)
    salt = secrets.token_bytes(16)
    password_hash = _derive_password(password, salt)
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        account = connection.execute(
            "SELECT id FROM accounts WHERE email = ?", (normalized,)
        ).fetchone()
        if account is None:
            connection.rollback()
            raise AccountError("No existe una cuenta con ese correo.")
        connection.execute(
            "UPDATE accounts SET password_salt = ?, password_hash = ? WHERE id = ?",
            (salt, password_hash, account["id"]),
        )
        connection.execute("DELETE FROM sessions WHERE account_id = ?", (account["id"],))
        connection.commit()


def change_password(database_path, account_id, current_password, new_password):
    with _connect(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        account = connection.execute(
            """
            SELECT id, password_salt, password_hash
            FROM accounts
            WHERE id = ?
            """,
            (account_id,),
        ).fetchone()
        if account is None:
            connection.rollback()
            raise AuthenticationError("No se pudo verificar la cuenta.")
        try:
            submitted_hash = _derive_password(current_password, account["password_salt"])
        except AccountError as exc:
            raise AuthenticationError("La contraseña actual no es válida.") from exc
        if not hmac.compare_digest(submitted_hash, account["password_hash"]):
            connection.rollback()
            raise AuthenticationError("La contraseña actual no es correcta.")

        salt = secrets.token_bytes(16)
        password_hash = _derive_password(new_password, salt)
        connection.execute(
            "UPDATE accounts SET password_salt = ?, password_hash = ? WHERE id = ?",
            (salt, password_hash, account["id"]),
        )
        connection.execute("DELETE FROM sessions WHERE account_id = ?", (account["id"],))
        connection.commit()


def backup_database(database_path, backup_path):
    source = Path(database_path)
    destination = Path(backup_path)
    if not source.is_file():
        raise AccountError("La base de datos no existe.")
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if destination.exists() and destination.is_symlink():
        raise RuntimeError("El destino de respaldo no puede ser un enlace simbólico.")
    with _connect(source) as source_connection:
        destination_connection = sqlite3.connect(destination, timeout=15)
        try:
            source_connection.backup(destination_connection)
            destination_connection.execute("PRAGMA integrity_check")
        finally:
            destination_connection.close()
    os.chmod(destination, 0o600)
    return str(destination)


def list_accounts(database_path):
    with _connect(database_path) as connection:
        return [
            dict(row)
            for row in connection.execute(
                """
                SELECT a.email, a.created_at,
                       s.status, s.paid_until
                FROM accounts AS a JOIN subscriptions AS s ON s.account_id = a.id
                ORDER BY a.created_at
                """
            )
        ]


def list_billing_events(database_path, email=None):
    with _connect(database_path) as connection:
        if email:
            normalized = _validate_email(email)
            rows = connection.execute(
                """
                SELECT a.email, b.action, b.reference, b.paid_until, b.created_at
                FROM billing_events AS b JOIN accounts AS a ON a.id = b.account_id
                WHERE a.email = ?
                ORDER BY b.created_at DESC
                """,
                (normalized,),
            )
        else:
            rows = connection.execute(
                """
                SELECT a.email, b.action, b.reference, b.paid_until, b.created_at
                FROM billing_events AS b JOIN accounts AS a ON a.id = b.account_id
                ORDER BY b.created_at DESC
                """
            )
        return [dict(row) for row in rows]
