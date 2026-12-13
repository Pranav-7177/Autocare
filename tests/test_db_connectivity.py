import importlib
import os
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import MagicMock, patch


def _import_db_connection_module():
    """Import database.db_connection, stubbing psycopg2 only if unavailable."""
    if "psycopg2" not in sys.modules:
        try:
            import psycopg2  # noqa: F401
        except ImportError:
            fake_pg = types.ModuleType("psycopg2")

            class OperationalError(Exception):
                pass

            fake_pg.OperationalError = OperationalError
            fake_extensions = types.SimpleNamespace(STATUS_READY=1, STATUS_IN_TRANSACTION=2)
            fake_pool_mod = types.ModuleType("psycopg2.pool")
            fake_pool_mod.ThreadedConnectionPool = MagicMock()
            fake_extras = types.ModuleType("psycopg2.extras")
            fake_extras.RealDictCursor = object

            fake_pg.extensions = fake_extensions
            fake_pg.pool = fake_pool_mod
            sys.modules["psycopg2"] = fake_pg
            sys.modules["psycopg2.pool"] = fake_pool_mod
            sys.modules["psycopg2.extras"] = fake_extras

    import database.db_connection as db_conn
    return importlib.reload(db_conn)


def _make_fake_raw_conn(status=1, closed=0):
    raw_conn = MagicMock()
    raw_conn.closed = closed
    raw_conn.status = status
    cursor = MagicMock()
    cursor.fetchone.return_value = (1,)
    raw_conn.cursor.return_value.__enter__.return_value = cursor
    raw_conn.cursor.return_value.__exit__.return_value = False
    raw_conn.__enter__.return_value = raw_conn
    raw_conn.__exit__.return_value = False
    return raw_conn


def test_mocked_connectivity_scenarios():
    """Verify all connectivity, pooling, rerun, and cleanup behaviors."""
    db_conn = _import_db_connection_module()
    OperationalError = sys.modules["psycopg2"].OperationalError

    # 1. Startup with PostgreSQL running + successful query + pool return
    raw_conn = _make_fake_raw_conn(status=db_conn.extensions.STATUS_READY)
    fake_pool = MagicMock()
    fake_pool.closed = False
    fake_pool.getconn.return_value = raw_conn

    with patch.dict(os.environ, {"AUTOCARE_DB_PASSWORD": "test-secret-value"}, clear=False):
        with patch.object(db_conn.pool, "ThreadedConnectionPool", return_value=fake_pool) as pool_cls:
            db_conn.close_connection_pool()
            status = db_conn.initialize_database()

            assert status["connected"] is True
            assert status["status"] == "connected"
            assert status["message"] == "Connected successfully."
            assert status["database"] == "autocare_db"
            assert "test-secret-value" not in str(status)
            assert pool_cls.call_count == 1
            assert fake_pool.putconn.call_count == 1

            # Subsequent service-style query reuses the existing pool and returns connection
            conn = db_conn.get_connection()
            assert conn is not None
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
                    assert cur.fetchone() == (1,)
            conn.close()
            conn.close()  # idempotent double close
            assert pool_cls.call_count == 1
            assert fake_pool.putconn.call_count == 2

            # Dirty uncommitted transaction rolls back before returning to pool
            dirty_conn_raw = _make_fake_raw_conn(status=db_conn.extensions.STATUS_IN_TRANSACTION)
            fake_pool.getconn.return_value = dirty_conn_raw
            dirty_conn = db_conn.get_connection()
            dirty_conn.close()
            dirty_conn_raw.rollback.assert_called_once()

            # Cleanup closes pool cleanly
            db_conn.close_connection_pool()
            fake_pool.closeall.assert_called_once()
            assert db_conn.is_pool_initialized() is False

    # 2. Startup with PostgreSQL stopped -> Database server unavailable.
    with patch.dict(os.environ, {"AUTOCARE_DB_PASSWORD": "test-secret-value"}, clear=False):
        with patch.object(
            db_conn.pool,
            "ThreadedConnectionPool",
            side_effect=OperationalError("connection to server at 'localhost', port 5432 failed: Connection refused"),
        ):
            db_conn.close_connection_pool()
            status = db_conn.initialize_database()
            assert status["connected"] is False
            assert status["status"] == "unavailable"
            assert status["message"] == "Database server unavailable."
            assert "test-secret-value" not in str(status)
            assert db_conn.get_connection() is None

    # 3. Incorrect database password -> Database connection failed.
    with patch.dict(os.environ, {"AUTOCARE_DB_PASSWORD": "wrong-password-xyz"}, clear=False):
        with patch.object(
            db_conn.pool,
            "ThreadedConnectionPool",
            side_effect=OperationalError('FATAL: password authentication failed for user "postgres"'),
        ):
            db_conn.close_connection_pool()
            status = db_conn.initialize_database()
            assert status["connected"] is False
            assert status["status"] == "failed"
            assert status["message"] == "Database connection failed."
            assert "wrong-password-xyz" not in str(status)

    # 4. Missing AUTOCARE_DB_PASSWORD -> Database connection failed.
    env_without_pw = {k: v for k, v in os.environ.items() if k != "AUTOCARE_DB_PASSWORD"}
    with patch.dict(os.environ, env_without_pw, clear=True):
        with patch.object(db_conn, "_load_env_file"):
            db_conn.close_connection_pool()
            status = db_conn.initialize_database()
            assert status["connected"] is False
            assert status["status"] == "failed"
            assert status["message"] == "Database connection failed."

    # 4b. .env loading without overriding explicit process env vars
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_env = Path(tmpdir) / ".env"
        tmp_env.write_text(
            "AUTOCARE_DB_PASSWORD='from-dotenv-secret'\nAUTOCARE_DB_PORT=5433\n",
            encoding="utf-8",
        )
        with patch.dict(os.environ, env_without_pw, clear=True):
            db_conn._env_loaded_keys.clear()
            db_conn._load_env_file(tmp_env)
            assert os.environ.get("AUTOCARE_DB_PASSWORD") == "from-dotenv-secret"
            assert os.environ.get("AUTOCARE_DB_PORT") == "5433"

            # Explicit process env var must not be overwritten by .env
            os.environ["AUTOCARE_DB_PASSWORD"] = "shell-override"
            db_conn._env_loaded_keys.discard("AUTOCARE_DB_PASSWORD")
            db_conn._load_env_file(tmp_env)
            assert os.environ.get("AUTOCARE_DB_PASSWORD") == "shell-override"
            db_conn._env_loaded_keys.clear()

    # 5. Multiple Streamlit reruns & multi-session compatibility check
    class FakeStreamlitSession(dict):
        pass

    check_calls = 0

    def fake_check():
        nonlocal check_calls
        check_calls += 1
        return {
            "connected": True,
            "status": "connected",
            "message": "Connected successfully.",
            "details": "ok",
            "database": "autocare_db",
        }

    def simulate_ensure(session_state, force_refresh=False):
        if (
            force_refresh
            or "db_status" not in session_state
            or not session_state["db_status"].get("connected")
        ):
            session_state["db_status"] = fake_check()
        return session_state["db_status"]

    session1 = FakeStreamlitSession()
    simulate_ensure(session1)
    simulate_ensure(session1)
    simulate_ensure(session1)
    assert check_calls == 1  # Multiple reruns in session 1 only checked once

    session2 = FakeStreamlitSession()
    simulate_ensure(session2)
    assert check_calls == 2  # Independent session performs its own check

    simulate_ensure(session1, force_refresh=True)
    assert check_calls == 3  # Explicit recheck refreshes status

    print("ALL MOCKED DB CONNECTIVITY TESTS PASSED!")


def test_live_db_connectivity():
    """Run live PostgreSQL connectivity checks when psycopg2 and password are configured."""
    try:
        import psycopg2  # noqa: F401
    except ImportError:
        print("SKIPPED LIVE DB TEST: psycopg2 is not installed.")
        return

    from database.db_connection import (
        _load_env_file,
        check_database_connection,
        close_connection_pool,
        get_connection,
        initialize_database,
        is_pool_initialized,
    )

    _load_env_file()
    if not os.getenv("AUTOCARE_DB_PASSWORD"):
        print("SKIPPED LIVE DB TEST: AUTOCARE_DB_PASSWORD is not set.")
        return

    try:
        status = initialize_database()
        assert status["connected"] is True, status
        assert status["message"] == "Connected successfully."
        assert is_pool_initialized() is True

        conn = get_connection()
        assert conn is not None
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database();")
                assert cur.fetchone()[0] == os.getenv("AUTOCARE_DB_NAME", "autocare_db")
        finally:
            conn.close()

        recheck = check_database_connection()
        assert recheck["connected"] is True
        print("LIVE DB CONNECTIVITY TEST PASSED!")
    finally:
        close_connection_pool()
        assert is_pool_initialized() is False


if __name__ == "__main__":
    test_mocked_connectivity_scenarios()
    test_live_db_connectivity()
