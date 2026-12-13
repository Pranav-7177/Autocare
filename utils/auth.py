import hashlib
import hmac
import secrets


VALID_ROLES = {"ADMIN", "STAFF"}
PBKDF2_SCHEME = "pbkdf2_sha256"
PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 260000
PBKDF2_SALT_BYTES = 16


def hash_password(password):
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")

    salt = secrets.token_hex(PBKDF2_SALT_BYTES)
    hashed = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    ).hex()

    return f"{PBKDF2_SCHEME}${PBKDF2_ITERATIONS}${salt}${hashed}"


def verify_password(password, stored_hash):
    """Verify a plaintext password against a stored PBKDF2-SHA256 hash."""
    if not isinstance(password, str) or not password:
        return False
    if not isinstance(stored_hash, str) or not stored_hash:
        return False

    parts = stored_hash.split("$")
    if len(parts) != 4:
        return False

    scheme, iterations_str, salt, expected_hex = parts
    if scheme != PBKDF2_SCHEME or not salt or not expected_hex:
        return False

    try:
        iterations = int(iterations_str)
    except ValueError:
        return False

    if iterations <= 0:
        return False

    computed_hex = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()

    return hmac.compare_digest(computed_hex, expected_hex)


def validate_role(role):
    """Validate and normalize a user role against the supported schema roles."""
    if not isinstance(role, str) or not role.strip():
        raise ValueError("Role is required.")

    normalized = role.strip().upper()
    if normalized not in VALID_ROLES:
        raise ValueError("Role must be ADMIN or STAFF.")

    return normalized


def is_user_active(user):
    """Return True if the user mapping represents an active user."""
    if not isinstance(user, dict):
        return False
    return bool(user.get("is_active", False))


def has_role(user, *allowed_roles):
    """Return True if the active user holds at least one of the allowed roles."""
    if not is_user_active(user):
        return False

    if not allowed_roles:
        return True

    normalized_allowed = {validate_role(r) for r in allowed_roles}
    user_role = user.get("role")
    if not isinstance(user_role, str):
        return False

    return user_role.strip().upper() in normalized_allowed


def is_admin(user):
    """Return True if the user is an active ADMIN."""
    return has_role(user, "ADMIN")


def require_authenticated(user):
    """Ensure a user dict is present and active, raising PermissionError otherwise."""
    if not isinstance(user, dict) or "user_id" not in user:
        raise PermissionError("Authentication required.")
    if not is_user_active(user):
        raise PermissionError("User account is inactive.")
    return user


def require_role(user, *allowed_roles):
    """Ensure the authenticated active user has one of the allowed roles."""
    require_authenticated(user)
    if allowed_roles and not has_role(user, *allowed_roles):
        roles_display = ", ".join(sorted({validate_role(r) for r in allowed_roles}))
        raise PermissionError(f"Access denied. Required role: {roles_display}.")
    return user
