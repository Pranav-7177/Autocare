from psycopg2.extras import RealDictCursor

from database.db_connection import get_connection
from services.user_service import validate_id, validate_password
from utils.auth import hash_password, require_role, verify_password


def _get_db_connection():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    return conn


def authenticate_user(username, password):
    """Authenticate a user by username and password and return safe user metadata."""
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username is required.")
    if not isinstance(password, str) or not password:
        raise ValueError("Password is required.")

    normalized_username = username.strip().lower()

    conn = _get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT
                    user_id,
                    username,
                    password_hash,
                    full_name,
                    email,
                    role,
                    is_active,
                    created_at
                FROM users
                WHERE LOWER(username) = %s;
                """,
                (normalized_username,),
            )
            user_row = cursor.fetchone()
    finally:
        conn.close()

    if user_row is None or not verify_password(password, user_row["password_hash"]):
        raise ValueError("Invalid username or password.")

    if not user_row["is_active"]:
        raise PermissionError("User account is inactive.")

    return {
        "user_id": user_row["user_id"],
        "username": user_row["username"],
        "full_name": user_row["full_name"],
        "email": user_row["email"],
        "role": user_row["role"],
        "is_active": user_row["is_active"],
        "created_at": user_row["created_at"],
    }


def change_password(user_id, current_password, new_password):
    """Verify a user's current password and update it to a new password."""
    validate_id(user_id, "user ID")
    if not isinstance(current_password, str) or not current_password:
        raise ValueError("Current password is required.")

    validated_new_password = validate_password(new_password)
    if validated_new_password == current_password:
        raise ValueError("New password must be different from current password.")

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT user_id, password_hash, is_active
                    FROM users
                    WHERE user_id = %s
                    FOR UPDATE;
                    """,
                    (user_id,),
                )
                user_row = cursor.fetchone()
                if user_row is None:
                    raise ValueError("User not found.")
                if not user_row["is_active"]:
                    raise PermissionError("User account is inactive.")
                if not verify_password(current_password, user_row["password_hash"]):
                    raise ValueError("Current password is incorrect.")

                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s
                    WHERE user_id = %s;
                    """,
                    (hash_password(validated_new_password), user_id),
                )
        return True
    finally:
        conn.close()


def authorize_action(current_user, *allowed_roles):
    """Verify that current_user is authenticated, active, and holds an allowed role."""
    return require_role(current_user, *allowed_roles)
