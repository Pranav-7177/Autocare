"""Sidebar components for DB health, user session, password updates, and navigation."""

import streamlit as st

from frontend.config import APP_ICON, APP_SUBTITLE, APP_TITLE
from frontend.utils.session import clear_user_session, refresh_database_connection
from frontend.utils.validators import passwords_match
from services.auth_service import change_password


def render_db_status_sidebar(db_status: dict) -> None:
    """Display the PostgreSQL connection status indicator in the Streamlit sidebar."""
    st.sidebar.subheader("Database Status")
    if db_status.get("connected"):
        st.sidebar.success(f"🟢 {db_status['message']}")
    elif db_status.get("status") == "unavailable":
        st.sidebar.error(f"🔴 {db_status['message']}")
    else:
        st.sidebar.error(f"🔴 {db_status['message']}")

    st.sidebar.caption(f"Database: `{db_status.get('database', 'autocare_db')}`")
    if st.sidebar.button("Recheck Connection", width="stretch"):
        refresh_database_connection()
        st.rerun()
    st.sidebar.divider()


def render_db_unavailable_banner(db_status: dict) -> None:
    """Display a user-friendly error view instead of crashing when DB is unavailable."""
    st.title(f"{APP_ICON} {APP_TITLE}")
    st.subheader(APP_SUBTITLE)
    st.error(db_status["message"])
    if db_status.get("details"):
        st.info(db_status["details"])
    st.markdown(
        "Verify that PostgreSQL is running and `AUTOCARE_DB_PASSWORD` is configured "
        "(either in `.env` or as an environment variable), then retry the connection."
    )
    if st.button("Retry Connection", type="primary"):
        refresh_database_connection()
        st.rerun()


def render_sidebar_account(current_user: dict) -> None:
    """Render sidebar account details, logout button, and change-password form."""
    st.sidebar.title("AutoCare Menu")
    st.sidebar.markdown(
        f"**{current_user['full_name']}**  \n"
        f"`@{current_user['username']}` · Role: `{current_user['role']}`"
    )

    if st.sidebar.button("Logout", width="stretch"):
        clear_user_session()
        st.rerun()

    with st.sidebar.expander("Change Password"):
        with st.form("change_password_form", clear_on_submit=True):
            current_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password")
            confirm_pw = st.text_input("Confirm New Password", type="password")
            pw_submit = st.form_submit_button("Update Password")

            if pw_submit:
                if not passwords_match(new_pw, confirm_pw):
                    st.error("New passwords do not match.")
                else:
                    try:
                        change_password(
                            current_user["user_id"],
                            current_pw,
                            new_pw,
                        )
                        st.success("Password updated successfully!")
                    except Exception as exc:
                        st.error(str(exc))


def build_navigation_pages(page_specs: list[tuple[str, str, str, object]]) -> list:
    """Build native st.Page objects from (title, icon, url_path, render_fn) tuples."""
    return [
        st.Page(render_fn, title=title, icon=icon, url_path=url_path, default=(idx == 0))
        for idx, (title, icon, url_path, render_fn) in enumerate(page_specs)
    ]
