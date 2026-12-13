from uuid import uuid4

from services.auth_service import (
    authenticate_user,
    authorize_action,
    change_password,
)
from services.user_service import (
    create_user,
    delete_user,
    set_user_active_status,
)


def test_auth_service():
    user_id = None
    suffix = uuid4().hex[:8]
    username = f"authuser_{suffix}"
    initial_password = "InitialPassword123"
    updated_password = "UpdatedPassword456"

    try:
        print("\n--- SETUP: CREATE TEMPORARY USER ---")
        user_id = create_user(
            username=username,
            password=initial_password,
            full_name="Auth Test User",
            email=f"{username}@example.com",
            role="STAFF",
        )

        print("\n--- TEST 1: VALID AUTHENTICATION ---")
        user = authenticate_user(username, initial_password)
        assert user["user_id"] == user_id
        assert user["username"] == username
        assert user["role"] == "STAFF"
        assert "password_hash" not in user

        print("\n--- TEST 2: INVALID PASSWORD ---")
        try:
            authenticate_user(username, "WrongPassword")
            assert False, "Expected ValueError for wrong password"
        except ValueError:
            pass

        print("\n--- TEST 3: UNKNOWN USER ---")
        try:
            authenticate_user(f"missing_{suffix}", initial_password)
            assert False, "Expected ValueError for unknown user"
        except ValueError:
            pass

        print("\n--- TEST 4: CHANGE PASSWORD ---")
        assert change_password(user_id, initial_password, updated_password) is True
        try:
            authenticate_user(username, initial_password)
            assert False, "Expected old password to fail"
        except ValueError:
            pass
        reauth_user = authenticate_user(username, updated_password)
        assert reauth_user["user_id"] == user_id

        print("\n--- TEST 5: ROLE AUTHORIZATION ---")
        assert authorize_action(reauth_user, "STAFF") is reauth_user
        try:
            authorize_action(reauth_user, "ADMIN")
            assert False, "Expected PermissionError for STAFF accessing ADMIN action"
        except PermissionError:
            pass

        print("\n--- TEST 6: INACTIVE USER BLOCKED ---")
        set_user_active_status(user_id, False)
        try:
            authenticate_user(username, updated_password)
            assert False, "Expected PermissionError for inactive user"
        except PermissionError:
            pass

        print("\nALL 6 AUTH SERVICE TESTS PASSED!")
    finally:
        if user_id is not None:
            try:
                delete_user(user_id)
            except Exception as exc:
                print("WARNING: Cleanup failed for user ID", user_id, repr(exc))


if __name__ == "__main__":
    test_auth_service()
