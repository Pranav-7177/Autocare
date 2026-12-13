"""Login page for unauthenticated sessions."""

import streamlit as st

from frontend.components.notifications import show_error
from frontend.config import APP_SUBTITLE, APP_TITLE, LOGO_PATH
from frontend.utils.session import refresh_database_connection, set_current_user
from services.auth_service import authenticate_user


def render() -> None:
    """Render the authentication gate for unauthenticated sessions."""
    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        if LOGO_PATH.is_file():
            c_img, c_txt = st.columns([0.16, 0.84])
            with c_img:
                st.image(str(LOGO_PATH), width=56)
            with c_txt:
                st.title(f"{APP_TITLE} Sign In")
                st.caption(APP_SUBTITLE)
        else:
            st.title(f"{APP_TITLE} Sign In")
            st.caption(APP_SUBTITLE)

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", width="stretch")

            if submitted:
                try:
                    user = authenticate_user(username, password)
                    set_current_user(user)
                    st.rerun()
                except ConnectionError as exc:
                    refresh_database_connection()
                    show_error(str(exc))
                except Exception as exc:
                    show_error(str(exc))
