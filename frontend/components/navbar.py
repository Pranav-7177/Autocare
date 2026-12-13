"""Reusable page header component with title, subtitle, breadcrumb, and user profile badge."""

from html import escape
import streamlit as st

from frontend.utils.session import get_current_user


def render_page_header(title: str, subtitle: str | None = None, breadcrumb: str | None = None) -> None:
    """Render a prominent page heading, subtitle, breadcrumb, and current user badge."""
    current_user = get_current_user()
    col_title, col_profile = st.columns([3.2, 1])

    with col_title:
        if breadcrumb:
            st.markdown(
                f"<div class='autocare-breadcrumb'>{escape(breadcrumb)}</div>",
                unsafe_allow_html=True,
            )
        st.title(title)
        if subtitle:
            st.markdown(
                f"<div class='autocare-page-subtitle'>{escape(subtitle)}</div>",
                unsafe_allow_html=True,
            )

    with col_profile:
        if current_user:
            st.markdown(
                f"<div class='autocare-user-pill'>"
                f"<b>{escape(str(current_user['full_name']))}</b><br/>"
                f"<code>@{escape(str(current_user['username']))}</code> · "
                f"<code>{escape(str(current_user['role']))}</code>"
                f"</div>",
                unsafe_allow_html=True,
            )
