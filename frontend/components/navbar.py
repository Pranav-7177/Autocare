"""Reusable top header and page title components."""

import streamlit as st

from frontend.config import APP_ICON, APP_SUBTITLE, APP_TITLE, LOGO_PATH


def render_app_banner(current_user: dict | None = None) -> None:
    """Render the main application banner at the top of authenticated views."""
    col_brand, col_profile = st.columns([3, 1])
    with col_brand:
        if LOGO_PATH.is_file():
            col_logo, col_text = st.columns([0.12, 0.88])
            with col_logo:
                st.image(str(LOGO_PATH), width=52)
            with col_text:
                st.title(f"{APP_ICON} {APP_TITLE}")
                st.subheader(APP_SUBTITLE)
        else:
            st.title(f"{APP_ICON} {APP_TITLE}")
            st.subheader(APP_SUBTITLE)

    with col_profile:
        if current_user:
            st.markdown(
                f"<div class='autocare-user-pill'>"
                f"<b>{current_user['full_name']}</b><br/>"
                f"<code>@{current_user['username']}</code> · <code>{current_user['role']}</code>"
                f"</div>",
                unsafe_allow_html=True,
            )


def render_page_header(title: str, subtitle: str | None = None, breadcrumb: str | None = None) -> None:
    """Render a consistent page title, optional breadcrumb, and subtitle."""
    if breadcrumb:
        st.markdown(f"<div class='autocare-breadcrumb'>{breadcrumb}</div>", unsafe_allow_html=True)
    st.title(title)
    if subtitle:
        st.write(subtitle)
