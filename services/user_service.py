import re

import psycopg2
from psycopg2.extras import RealDictCursor

from database.db_connection import get_connection
from utils.auth import hash_password, validate_role


USER_PUBLIC_COLUMNS = (
    "user_id, username, full_name, email, role, is_active, created_at"
)


def _get_db_connection():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    return conn


def validate_id(value, field_name="user ID"):
    """Validate that an identifier is a positive integer."""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"Invalid {field_name}.")


def validate_username(username):
    """Validate and normalize a username."""
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username is required.")

    normalized = username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,50}", normalized):
        raise ValueError(
            "Username must be 3-50 characters using letters, numbers, '.', '_', or '-'."
        )
    return normalized


def validate_full_name(full_name):
    """Validate and normalize a user's full name."""
    if not isinstance(full_name, str) or not full_name.strip():
        raise ValueError("Full name is required.")

    normalized = full_name.strip()
    if len(normalized) > 100:
        raise ValueError("Full name cannot exceed 100 characters.")
    return normalized


def validate_email(email):
    """Validate and normalize an optional email address."""
    if email is None:
        return None
    if not isinstance(email, str):
        raise ValueError("Enter a valid email address.")

    normalized = email.strip().lower()
    if not normalized:
        return None
    if len(normalized) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
        raise ValueError("Enter a valid email address.")
    return normalized


def validate_password(password):
    """Validate a plaintext password for user creation or password updates."""
    if not isinstance(password, str) or not password or not password.strip():
        raise ValueError("Password is required.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    return password


def _ensure_other_active_admin_exists(cursor, user_id):
    """Prevent removing, demoting, or deactivating the last active ADMIN."""
    cursor.execute(
        """
        SELECT role, is_active
        FROM users
        WHERE user_id = %s
        FOR UPDATE;
        """,
        (user_id,),
    )
    target = cursor.fetchone()
    if target is None:
        raise ValueError("User not found.")

    if target["role"] == "ADMIN" and target["is_active"]:
        cursor.execute(
            """
            SELECT COUNT(*) AS active_admins
            FROM users
            WHERE role = 'ADMIN'
              AND is_active = TRUE
              AND user_id <> %s;
            """,
            (user_id,),
        )
        remaining = cursor.fetchone()["active_admins"]
        if remaining == 0:
            raise ValueError(
                "Cannot deactivate, demote, or delete the last active admin."
            )


def create_user(
    username,
    password,
    full_name,
    email=None,
    role="STAFF",
    is_active=True,
):
    """Create a new user account and return its user_id."""
    normalized_username = validate_username(username)
    validated_password = validate_password(password)
    normalized_name = validate_full_name(full_name)
    normalized_email = validate_email(email)
    normalized_role = validate_role(role)

    if not isinstance(is_active, bool):
        raise ValueError("is_active must be True or False.")

    password_hash = hash_password(validated_password)

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO users (
                        username,
                        password_hash,
                        full_name,
                        email,
                        role,
                        is_active
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING user_id;
                    """,
                    (
                        normalized_username,
                        password_hash,
                        normalized_name,
                        normalized_email,
                        normalized_role,
                        is_active,
                    ),
                )
                return cursor.fetchone()[0]
    except psycopg2.errors.UniqueViolation as exc:
        raise ValueError("Username or email already exists.") from exc
    finally:
        conn.close()


def get_all_users(include_inactive=True):
    """Fetch all users without exposing password hashes."""
    if not isinstance(include_inactive, bool):
        raise ValueError("include_inactive must be True or False.")

    conn = _get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            if include_inactive:
                cursor.execute(
                    f"""
                    SELECT {USER_PUBLIC_COLUMNS}
                    FROM users
                    ORDER BY user_id;
                    """
                )
            else:
                cursor.execute(
                    f"""
                    SELECT {USER_PUBLIC_COLUMNS}
                    FROM users
                    WHERE is_active = TRUE
                    ORDER BY user_id;
                    """
                )
            return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Fetch a single user by user_id without exposing password_hash."""
    validate_id(user_id, "user ID")

    conn = _get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                f"""
                SELECT {USER_PUBLIC_COLUMNS}
                FROM users
                WHERE user_id = %s;
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def get_user_by_username(username):
    """Fetch a single user by username without exposing password_hash."""
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Username is required.")

    normalized_username = username.strip().lower()

    conn = _get_db_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                f"""
                SELECT {USER_PUBLIC_COLUMNS}
                FROM users
                WHERE LOWER(username) = %s;
                """,
                (normalized_username,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()


def update_user(user_id, full_name, email=None, role=None, is_active=None):
    """Update a user's profile, role, and/or active status."""
    validate_id(user_id, "user ID")
    normalized_name = validate_full_name(full_name)
    normalized_email = validate_email(email)
    normalized_role = validate_role(role) if role is not None else None

    if is_active is not None and not isinstance(is_active, bool):
        raise ValueError("is_active must be True or False.")

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                will_demote = normalized_role is not None and normalized_role != "ADMIN"
                will_deactivate = is_active is False
                if will_demote or will_deactivate:
                    _ensure_other_active_admin_exists(cursor, user_id)

                cursor.execute(
                    f"""
                    UPDATE users
                    SET full_name = %s,
                        email = %s,
                        role = COALESCE(%s, role),
                        is_active = COALESCE(%s, is_active)
                    WHERE user_id = %s
                    RETURNING {USER_PUBLIC_COLUMNS};
                    """,
                    (
                        normalized_name,
                        normalized_email,
                        normalized_role,
                        is_active,
                        user_id,
                    ),
                )
                updated = cursor.fetchone()
                if updated is None:
                    raise ValueError("User not found.")
                return dict(updated)
    except psycopg2.errors.UniqueViolation as exc:
        raise ValueError("Email already exists.") from exc
    finally:
        conn.close()


def set_user_active_status(user_id, is_active):
    """Activate or deactivate a user account."""
    validate_id(user_id, "user ID")
    if not isinstance(is_active, bool):
        raise ValueError("is_active must be True or False.")

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                if not is_active:
                    _ensure_other_active_admin_exists(cursor, user_id)

                cursor.execute(
                    f"""
                    UPDATE users
                    SET is_active = %s
                    WHERE user_id = %s
                    RETURNING {USER_PUBLIC_COLUMNS};
                    """,
                    (is_active, user_id),
                )
                updated = cursor.fetchone()
                if updated is None:
                    raise ValueError("User not found.")
                return dict(updated)
    finally:
        conn.close()


def reset_user_password(user_id, new_password):
    """Administratively reset a user's password."""
    validate_id(user_id, "user ID")
    validated_password = validate_password(new_password)
    password_hash = hash_password(validated_password)

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s
                    WHERE user_id = %s
                    RETURNING user_id;
                    """,
                    (password_hash, user_id),
                )
                updated = cursor.fetchone()
                if updated is None:
                    raise ValueError("User not found.")
                return True
    finally:
        conn.close()


def delete_user(user_id):
    """Delete a user by user_id after ensuring an active admin remains."""
    validate_id(user_id, "user ID")

    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                _ensure_other_active_admin_exists(cursor, user_id)

                cursor.execute(
                    """
                    DELETE FROM users
                    WHERE user_id = %s
                    RETURNING user_id;
                    """,
                    (user_id,),
                )
                deleted = cursor.fetchone()
                if deleted is None:
                    raise ValueError("User not found.")
                return True
    except psycopg2.errors.ForeignKeyViolation as exc:
        raise ValueError(
            "User cannot be deleted because it is referenced by other records."
        ) from exc
    finally:
        conn.close()
