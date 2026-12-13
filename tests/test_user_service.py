from uuid import uuid4

from services.user_service import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_id,
    get_user_by_username,
    reset_user_password,
    set_user_active_status,
    update_user,
)


def test_user_service():
    created_user_id = None
    suffix = uuid4().hex[:8]
    username = f"testuser_{suffix}"
    email = f"{username}@example.com"

    try:
        print("\n--- TEST 1: CREATE USER ---")
        created_user_id = create_user(
            username=username,
            password="TempPassword123",
            full_name="Test Staff User",
            email=email,
            role="STAFF",
        )
        assert isinstance(created_user_id, int) and created_user_id > 0
        print("Created User ID:", created_user_id)

        print("\n--- TEST 2: GET USER BY ID & USERNAME ---")
        user_by_id = get_user_by_id(created_user_id)
        assert user_by_id is not None
        assert user_by_id["username"] == username
        assert user_by_id["role"] == "STAFF"
        assert user_by_id["is_active"] is True
        assert "password_hash" not in user_by_id

        user_by_name = get_user_by_username(username.upper())
        assert user_by_name is not None
        assert user_by_name["user_id"] == created_user_id

        print("\n--- TEST 3: GET ALL USERS ---")
        users = get_all_users()
        assert any(u["user_id"] == created_user_id for u in users)
        assert all("password_hash" not in u for u in users)

        print("\n--- TEST 4: DUPLICATE USERNAME REJECTED ---")
        try:
            create_user(
                username=username,
                password="TempPassword123",
                full_name="Duplicate User",
                role="STAFF",
            )
            assert False, "Expected ValueError for duplicate username"
        except ValueError:
            pass

        print("\n--- TEST 5: UPDATE USER ---")
        updated = update_user(
            user_id=created_user_id,
            full_name="Updated Staff Name",
            email=f"updated_{suffix}@example.com",
            role="STAFF",
            is_active=True,
        )
        assert updated["full_name"] == "Updated Staff Name"
        assert updated["email"] == f"updated_{suffix}@example.com"

        print("\n--- TEST 6: DEACTIVATE & REACTIVATE USER ---")
        deactivated = set_user_active_status(created_user_id, False)
        assert deactivated["is_active"] is False
        active_only = get_all_users(include_inactive=False)
        assert all(u["user_id"] != created_user_id for u in active_only)

        reactivated = set_user_active_status(created_user_id, True)
        assert reactivated["is_active"] is True

        print("\n--- TEST 7: RESET USER PASSWORD ---")
        assert reset_user_password(created_user_id, "ResetPass456") is True

        print("\n--- TEST 8: DELETE USER ---")
        assert delete_user(created_user_id) is True
        assert get_user_by_id(created_user_id) is None
        created_user_id = None

        print("\nALL 8 USER SERVICE TESTS PASSED!")
    finally:
        if created_user_id is not None:
            try:
                delete_user(created_user_id)
            except Exception as exc:
                print("WARNING: Cleanup failed for user ID", created_user_id, repr(exc))


if __name__ == "__main__":
    test_user_service()
