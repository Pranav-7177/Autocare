"""Session state management, navigation page registry, and DB status caching helpers."""

import streamlit as st

from database.db_connection import check_database_connection

TRANSIENT_EDIT_KEYS = (
    "edit_customer",
    "edit_vehicle",
    "edit_job",
    "edit_user",
)


def init_session_state() -> None:
    """Initialize expected session keys without overwriting existing values."""
    if "current_user" not in st.session_state:
        st.session_state["current_user"] = None


def ensure_database_connection(force_refresh: bool = False) -> dict:
    """Ensure DB connectivity is verified once per session and reused across reruns."""
    if (
        force_refresh
        or "db_status" not in st.session_state
        or not st.session_state["db_status"].get("connected")
    ):
        st.session_state["db_status"] = check_database_connection()

    return st.session_state["db_status"]


def refresh_database_connection() -> dict:
    """Force a fresh database connectivity check and cache it in session state."""
    st.session_state["db_status"] = check_database_connection()
    return st.session_state["db_status"]


def get_current_user():
    """Return the currently authenticated user dict or None."""
    return st.session_state.get("current_user")


def set_current_user(user: dict) -> None:
    """Store the authenticated user dict in session state."""
    st.session_state["current_user"] = user


@st.cache_data(ttl=15, show_spinner=False)
def load_dashboard_bundle() -> dict:
    """Cache read-only dashboard query bundle briefly to cut WAN round-trips across reruns."""
    from services.reports_service import get_dashboard_bundle

    return get_dashboard_bundle()


def invalidate_dashboard_cache() -> None:
    """Clear short-lived dashboard query bundle cache after mutating CRUD actions."""
    load_dashboard_bundle.clear()


def clear_user_session() -> None:
    """Clear authenticated user, cached edit records, and dashboard cache on logout."""
    st.session_state.pop("current_user", None)
    st.session_state.pop("_autocare_nav_pages", None)
    for key in TRANSIENT_EDIT_KEYS:
        st.session_state.pop(key, None)
    invalidate_dashboard_cache()


def register_navigation_pages(pages_by_url: dict) -> None:
    """Store registered st.Page objects keyed by url_path for cross-page navigation."""
    st.session_state["_autocare_nav_pages"] = pages_by_url


def get_navigation_page(url_path: str):
    """Retrieve a registered st.Page object by its url_path, or None."""
    return st.session_state.get("_autocare_nav_pages", {}).get(url_path)
