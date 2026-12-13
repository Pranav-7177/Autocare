"""Admin-only User Management page with role and account-status indicators."""

import streamlit as st

from frontend.components.cards import render_kpi_row
from frontend.components.navbar import render_page_header
from frontend.components.notifications import render_status_badge, show_error, show_success, show_warning
from frontend.components.tables import render_searchable_table
from frontend.config import USER_ROLES
from frontend.utils.helpers import records_to_dataframe
from frontend.utils.session import get_current_user
from frontend.utils.validators import passwords_match
from services.user_service import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_id,
    reset_user_password,
    set_user_active_status,
    update_user,
)
from utils.auth import require_role


def render(current_user: dict | None = None) -> None:
    """Render the Admin-only Users Management module."""
    if current_user is None:
        current_user = get_current_user()
    require_role(current_user, "ADMIN")

    render_page_header(
        "User Management",
        subtitle="Manage staff and administrator accounts, roles, and access.",
        breadcrumb="Navigation / User Management",
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "➕ Add User",
        "📋 View Users",
        "✏️ Update User",
        "🔑 Reset Password",
        "⚙️ Status & Delete",
    ])

    with tab1:
        st.subheader("Create New User")
        with st.form("add_user_form", clear_on_submit=True):
            username = st.text_input("Username", key="add_user_username")
            full_name = st.text_input("Full Name", key="add_user_full_name")
            email = st.text_input("Email (optional)", key="add_user_email")
            role = st.selectbox("Role", USER_ROLES, key="add_user_role")
            password = st.text_input("Password", type="password", key="add_user_password")
            confirm_password = st.text_input(
                "Confirm Password", type="password", key="add_user_confirm_password"
            )
            is_active = st.checkbox("Active Account", value=True, key="add_user_is_active")
            submit = st.form_submit_button("Create User")

            if submit:
                if not passwords_match(password, confirm_password):
                    show_error("Passwords do not match.")
                else:
                    try:
                        user_id = create_user(
                            username=username,
                            password=password,
                            full_name=full_name,
                            email=email or None,
                            role=role,
                            is_active=is_active,
                        )
                        show_success(f"User created successfully! ID: {user_id}")
                    except Exception as exc:
                        show_error(str(exc))

    with tab2:
        st.subheader("All Users")
        col_refresh, col_filter = st.columns([1, 3])
        with col_refresh:
            if st.button("Refresh Users"):
                st.rerun()
        with col_filter:
            include_inactive = st.checkbox("Include inactive users", value=True)

        try:
            users = get_all_users(include_inactive=include_inactive)
            if users:
                admins_count = sum(1 for u in users if u["role"] == "ADMIN")
                active_count = sum(1 for u in users if u["is_active"])
                render_kpi_row([
                    ("Total Users", len(users)),
                    ("Active Accounts", active_count),
                    ("Administrators", admins_count),
                    ("Staff Accounts", len(users) - admins_count),
                ])

            df_users = records_to_dataframe(
                users,
                labels={"user_id": "User ID", "is_active": "Status", "created_at": "Created At"},
                bool_fields=("is_active",),
                bool_labels={"is_active": ("Active", "Inactive")},
                datetime_fields=("created_at",),
                status_fields=("role",),
            )
            filtered_users = render_searchable_table(
                df_users,
                search_label="Search Users (Username, Name, Email, Role)",
                search_key="users_table_search",
                empty_message="No users found.",
                sort_options=["User ID", "Username", "Role", "Status"],
            )
            if not filtered_users.empty:
                show_success(f"Total Users Shown: {len(filtered_users)}")

            if users:
                with st.expander("User Role & Account Status Badges"):
                    for u in users:
                        col_u, col_r, col_s = st.columns([2, 1, 1])
                        with col_u:
                            st.write(f"**{u['full_name']}** (`@{u['username']}`)")
                        with col_r:
                            render_status_badge(u["role"], label="Role")
                        with col_s:
                            render_status_badge("ACTIVE" if u["is_active"] else "INACTIVE", label="Account")
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Update User Details")
        user_id = st.number_input("Enter User ID", min_value=1, step=1, key="update_user_id")

        if st.button("Find User"):
            try:
                user = get_user_by_id(int(user_id))
                if user:
                    st.session_state["edit_user"] = user
                else:
                    st.session_state.pop("edit_user", None)
                    show_warning("User not found.")
            except Exception as exc:
                show_error(str(exc))

        user_to_edit = st.session_state.get("edit_user")
        if user_to_edit and user_to_edit["user_id"] == user_id:
            with st.form("update_user_form"):
                st.text_input(
                    "Username",
                    value=user_to_edit["username"],
                    disabled=True,
                    key="update_user_username",
                )
                full_name = st.text_input(
                    "Full Name",
                    value=user_to_edit["full_name"] or "",
                    key="update_user_full_name",
                )
                email = st.text_input(
                    "Email",
                    value=user_to_edit["email"] or "",
                    key="update_user_email",
                )
                role = st.selectbox(
                    "Role",
                    USER_ROLES,
                    index=USER_ROLES.index(user_to_edit["role"]),
                    key="update_user_role",
                )
                is_active = st.checkbox(
                    "Active Account",
                    value=bool(user_to_edit["is_active"]),
                    key="update_user_is_active",
                )
                update_submit = st.form_submit_button("Save Changes")

                if update_submit:
                    if (
                        user_to_edit["user_id"] == current_user["user_id"]
                        and (not is_active or role != "ADMIN")
                    ):
                        show_error("You cannot deactivate or demote your own logged-in admin account.")
                    else:
                        try:
                            updated = update_user(
                                user_id=int(user_id),
                                full_name=full_name,
                                email=email or None,
                                role=role,
                                is_active=is_active,
                            )
                            st.session_state["edit_user"] = updated
                            show_success("User updated successfully!")
                        except Exception as exc:
                            show_error(str(exc))

    with tab4:
        st.subheader("Reset User Password")
        with st.form("reset_password_form", clear_on_submit=True):
            reset_id = st.number_input("User ID", min_value=1, step=1, key="reset_pw_user_id")
            new_pw = st.text_input("New Password", type="password")
            confirm_pw = st.text_input("Confirm New Password", type="password")
            reset_submit = st.form_submit_button("Reset Password")

            if reset_submit:
                if not passwords_match(new_pw, confirm_pw):
                    show_error("Passwords do not match.")
                else:
                    try:
                        reset_user_password(int(reset_id), new_pw)
                        show_success(f"Password reset for user ID {int(reset_id)}.")
                    except Exception as exc:
                        show_error(str(exc))

    with tab5:
        st.subheader("Activate / Deactivate User")
        status_id = st.number_input("User ID", min_value=1, step=1, key="status_user_id")
        col_act, col_deact = st.columns(2)
        with col_act:
            if st.button("Activate User", width="stretch"):
                try:
                    updated = set_user_active_status(int(status_id), True)
                    show_success(f"User {updated['username']} activated.")
                except Exception as exc:
                    show_error(str(exc))
        with col_deact:
            if st.button("Deactivate User", width="stretch"):
                if int(status_id) == current_user["user_id"]:
                    show_error("You cannot deactivate your own logged-in account.")
                else:
                    try:
                        updated = set_user_active_status(int(status_id), False)
                        show_success(f"User {updated['username']} deactivated.")
                    except Exception as exc:
                        show_error(str(exc))

        st.divider()
        st.subheader("Delete User")
        delete_id = st.number_input("User ID to Delete", min_value=1, step=1, key="delete_user_id")
        confirm_delete = st.checkbox(
            "I confirm that I want to delete this user.",
            key="confirm_delete_user",
        )
        if st.button("Delete User", type="primary"):
            if not confirm_delete:
                show_warning("Please confirm before deleting.")
            elif int(delete_id) == current_user["user_id"]:
                show_error("You cannot delete your own logged-in account.")
            else:
                try:
                    delete_user(int(delete_id))
                    show_success(f"User {int(delete_id)} deleted successfully!")
                except Exception as exc:
                    show_error(str(exc))
