from utils.auth import (
    has_role,
    hash_password,
    is_admin,
    is_user_active,
    require_authenticated,
    require_role,
    validate_role,
    verify_password,
)


def test_auth_utils():
    # 1. Password hashing & verification
    hashed = hash_password("SecretPass123!")
    assert hashed.startswith("pbkdf2_sha256$260000$")
    assert verify_password("SecretPass123!", hashed) is True
    assert verify_password("WrongPass", hashed) is False
    assert verify_password("", hashed) is False
    assert verify_password("SecretPass123!", "malformed-hash") is False
    assert verify_password("SecretPass123!", "pbkdf2_sha256$0$salt$abc") is False
    assert verify_password("SecretPass123!", "argon2$260000$salt$abc") is False

    # Salted hashes should differ across calls
    hashed2 = hash_password("SecretPass123!")
    assert hashed != hashed2
    assert verify_password("SecretPass123!", hashed2) is True

    # 2. Role validation
    assert validate_role("admin") == "ADMIN"
    assert validate_role("  Staff ") == "STAFF"
    try:
        validate_role("MANAGER")
        assert False, "Expected ValueError for unsupported role"
    except ValueError:
        pass

    # 3. RBAC helpers
    admin_user = {"user_id": 1, "username": "admin", "role": "ADMIN", "is_active": True}
    staff_user = {"user_id": 2, "username": "staff01", "role": "STAFF", "is_active": True}
    inactive_admin = {"user_id": 3, "username": "oldadmin", "role": "ADMIN", "is_active": False}

    assert is_user_active(admin_user) is True
    assert is_user_active(inactive_admin) is False
    assert is_user_active(None) is False

    assert is_admin(admin_user) is True
    assert is_admin(staff_user) is False
    assert is_admin(inactive_admin) is False

    assert has_role(staff_user, "STAFF") is True
    assert has_role(staff_user, "ADMIN", "STAFF") is True
    assert has_role(staff_user, "ADMIN") is False
    assert has_role(inactive_admin, "ADMIN") is False

    assert require_authenticated(staff_user) is staff_user
    assert require_role(admin_user, "ADMIN") is admin_user

    for invalid_call in (
        lambda: require_authenticated(None),
        lambda: require_authenticated(inactive_admin),
        lambda: require_role(staff_user, "ADMIN"),
        lambda: require_role(inactive_admin, "ADMIN"),
    ):
        try:
            invalid_call()
            assert False, "Expected PermissionError"
        except PermissionError:
            pass

    print("ALL AUTH UTILITY TESTS PASSED!")


if __name__ == "__main__":
    test_auth_utils()
