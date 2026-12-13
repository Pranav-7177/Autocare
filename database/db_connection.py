import atexit
import os
from pathlib import Path
import threading

import psycopg2
from psycopg2 import extensions, pool


DEFAULT_DB_HOST = "localhost"
DEFAULT_DB_NAME = "autocare_db"
DEFAULT_DB_USER = "postgres"
DEFAULT_DB_PORT = 5432
LOCAL_DB_HOSTS = {"localhost", "127.0.0.1", "::1"}
POOL_MIN_CONN = 1
POOL_MAX_CONN = 10
CONNECT_TIMEOUT_SECONDS = 5

ENV_FILE_PATH = Path(__file__).resolve().parent.parent / ".env"

_pool_lock = threading.Lock()
_connection_pool = None
_last_error = None
_env_loaded_keys = set()


def _load_env_file(env_path=ENV_FILE_PATH):
    """Load database settings from a local .env file without overriding shell env vars."""
    if not env_path.is_file():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue

        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in ("'", '"')
        ):
            value = value[1:-1]

        is_external = key in os.environ and key not in _env_loaded_keys and bool(os.environ[key])
        if is_external:
            continue

        if value:
            os.environ[key] = value
            _env_loaded_keys.add(key)
        elif key in _env_loaded_keys:
            os.environ.pop(key, None)
            _env_loaded_keys.discard(key)


def _read_streamlit_secret(key):
    """Safely retrieve a configuration key from st.secrets when running on Streamlit."""
    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is None:
            return None

        if key in secrets:
            val = secrets[key]
            return str(val).strip() if val is not None and str(val).strip() else None

        for section_name in ("autocare_db", "postgres", "postgresql", "database"):
            if section_name in secrets:
                section = secrets[section_name]
                if hasattr(section, "__contains__") and key in section:
                    val = section[key]
                    return str(val).strip() if val is not None and str(val).strip() else None
    except Exception:
        return None
    return None


def _get_config_value(key, default=None):
    """Resolve a setting from process environment / .env first, then Streamlit secrets."""
    env_val = os.getenv(key)
    if env_val is not None and str(env_val).strip():
        return str(env_val).strip()

    secret_val = _read_streamlit_secret(key)
    if secret_val is not None:
        return secret_val

    return default


def _get_db_config():
    """Read non-sensitive connection settings and password from env/.env or st.secrets."""
    _load_env_file()

    port_raw = _get_config_value("AUTOCARE_DB_PORT", str(DEFAULT_DB_PORT))
    try:
        port = int(port_raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid AUTOCARE_DB_PORT value: {port_raw}") from exc

    password = _get_config_value("AUTOCARE_DB_PASSWORD")
    if not password:
        raise ValueError(
            "AUTOCARE_DB_PASSWORD is not configured. Set it in .env locally or in Streamlit Secrets."
        )

    host = _get_config_value("AUTOCARE_DB_HOST", DEFAULT_DB_HOST)
    sslmode = _get_config_value("AUTOCARE_DB_SSLMODE")
    if not sslmode and host.strip().lower() not in LOCAL_DB_HOSTS:
        sslmode = "require"

    config = {
        "host": host,
        "database": _get_config_value("AUTOCARE_DB_NAME", DEFAULT_DB_NAME),
        "user": _get_config_value("AUTOCARE_DB_USER", DEFAULT_DB_USER),
        "password": password,
        "port": port,
        "connect_timeout": CONNECT_TIMEOUT_SECONDS,
    }
    if sslmode:
        config["sslmode"] = sslmode

    return config


def _classify_connection_error(exc):
    """Map an exception into a user-facing status without exposing credentials."""
    if isinstance(exc, ValueError):
        return {
            "connected": False,
            "status": "failed",
            "message": "Database connection failed.",
            "details": str(exc),
        }

    raw_msg = str(exc).strip()
    lower_msg = raw_msg.lower()

    auth_or_config_markers = (
        "password authentication failed",
        "no password supplied",
        "fe_sendauth",
        "does not exist",
        "authentication",
    )
    if any(marker in lower_msg for marker in auth_or_config_markers):
        return {
            "connected": False,
            "status": "failed",
            "message": "Database connection failed.",
            "details": raw_msg or "Authentication or database configuration failed.",
        }

    unavailable_markers = (
        "connection refused",
        "could not connect to server",
        "connection to server",
        "timeout",
        "timed out",
        "network is unreachable",
        "could not translate host name",
        "name or service not known",
        "server closed the connection",
        "the database system is starting up",
    )
    if any(marker in lower_msg for marker in unavailable_markers):
        return {
            "connected": False,
            "status": "unavailable",
            "message": "Database server unavailable.",
            "details": raw_msg or "PostgreSQL server is not reachable.",
        }

    if isinstance(exc, psycopg2.OperationalError):
        return {
            "connected": False,
            "status": "unavailable",
            "message": "Database server unavailable.",
            "details": raw_msg or "PostgreSQL server is unavailable.",
        }

    return {
        "connected": False,
        "status": "failed",
        "message": "Database connection failed.",
        "details": raw_msg or repr(exc),
    }


class _PooledConnection:
    """Wrapper around a pooled psycopg2 connection returning it to the pool on close()."""

    def __init__(self, conn_pool, conn):
        self._pool = conn_pool
        self._conn = conn
        self._returned = False

    def close(self):
        if self._returned:
            return
        self._returned = True

        try:
            if getattr(self._pool, "closed", False):
                if not self._conn.closed:
                    self._conn.close()
                return

            if self._conn.closed:
                self._pool.putconn(self._conn, close=True)
            else:
                if self._conn.status != extensions.STATUS_READY:
                    self._conn.rollback()
                self._pool.putconn(self._conn)
        except Exception:
            try:
                if not self._conn.closed:
                    self._conn.close()
            except Exception:
                pass

    def __enter__(self):
        self._conn.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return self._conn.__exit__(exc_type, exc_val, exc_tb)

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def __del__(self):
        if not getattr(self, "_returned", True):
            self.close()


def _ensure_pool_locked():
    """Initialize the ThreadedConnectionPool under _pool_lock if not already created."""
    global _connection_pool, _last_error

    if _connection_pool is not None and not getattr(_connection_pool, "closed", False):
        return _connection_pool

    config = _get_db_config()
    _connection_pool = pool.ThreadedConnectionPool(
        POOL_MIN_CONN,
        POOL_MAX_CONN,
        **config,
    )
    _last_error = None
    return _connection_pool


def get_connection():
    """Acquire a PostgreSQL connection from the pool, or return None on failure."""
    global _connection_pool, _last_error

    with _pool_lock:
        try:
            conn_pool = _ensure_pool_locked()
            raw_conn = conn_pool.getconn()
            if raw_conn.closed:
                conn_pool.putconn(raw_conn, close=True)
                raw_conn = conn_pool.getconn()
            _last_error = None
            return _PooledConnection(conn_pool, raw_conn)
        except Exception as exc:
            _last_error = _classify_connection_error(exc)
            print("DATABASE ERROR:", _last_error["details"])
            if _connection_pool is not None and getattr(_connection_pool, "closed", False):
                _connection_pool = None
            return None


def check_database_connection():
    """Verify PostgreSQL availability and autocare_db access using get_connection()."""
    global _last_error

    _load_env_file()
    db_name = _get_config_value("AUTOCARE_DB_NAME", DEFAULT_DB_NAME)
    host = _get_config_value("AUTOCARE_DB_HOST", DEFAULT_DB_HOST)
    port = _get_config_value("AUTOCARE_DB_PORT", str(DEFAULT_DB_PORT))

    conn = get_connection()
    if conn is None:
        with _pool_lock:
            error_info = dict(_last_error) if _last_error else {
                "connected": False,
                "status": "failed",
                "message": "Database connection failed.",
                "details": "Unable to establish a database connection.",
            }
        error_info["database"] = db_name
        return error_info

    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1;")
            cursor.fetchone()
        return {
            "connected": True,
            "status": "connected",
            "message": "Connected successfully.",
            "details": f"Connected to {db_name} on {host}:{port}.",
            "database": db_name,
        }
    except Exception as exc:
        error_info = _classify_connection_error(exc)
        error_info["database"] = db_name
        with _pool_lock:
            _last_error = error_info
        close_connection_pool()
        return error_info
    finally:
        conn.close()


def initialize_database():
    """Initialize pooled connectivity and return the current connection health status."""
    return check_database_connection()


def close_connection_pool():
    """Close all connections in the pool and reset pool state."""
    global _connection_pool
    with _pool_lock:
        if _connection_pool is not None:
            try:
                _connection_pool.closeall()
            except Exception:
                pass
            _connection_pool = None


def is_pool_initialized():
    """Return True if a connection pool is currently active."""
    with _pool_lock:
        return (
            _connection_pool is not None
            and not getattr(_connection_pool, "closed", False)
        )


atexit.register(close_connection_pool)
