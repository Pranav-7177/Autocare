"""Standardized notification and color-coded status badge helpers."""

from html import escape
import streamlit as st

_GREEN_STATUSES = {
    "COMPLETED",
    "CLOSED",
    "PAID",
    "APPROVED",
    "IN_STOCK",
    "IN STOCK",
    "AVAILABLE",
    "ACTIVE",
    "SUCCESS",
    "YES",
}
_BLUE_STATUSES = {
    "IN_PROGRESS",
    "IN PROGRESS",
    "OPEN",
    "ASSIGNED",
    "SENT",
    "DRAFT",
    "STAFF",
}
_PURPLE_STATUSES = {
    "INSPECTION",
}
_AMBER_STATUSES = {
    "PENDING",
    "PARTIALLY_PAID",
    "PARTIALLY PAID",
    "AWAITING_APPROVAL",
    "AWAITING APPROVAL",
    "ESTIMATE_PENDING",
    "ESTIMATE PENDING",
    "WAITING_FOR_PARTS",
    "WAITING FOR PARTS",
    "LOW_STOCK",
    "LOW STOCK",
    "REVISED",
    "ADMIN",
}
_RED_STATUSES = {
    "CANCELLED",
    "UNPAID",
    "FAILED",
    "REJECTED",
    "OUT_OF_STOCK",
    "OUT OF STOCK",
    "INACTIVE",
    "BUSY",
    "UNAVAILABLE",
}


def get_status_tone(status: str | None) -> str:
    """Return a CSS badge color tone for a given status label."""
    if not status:
        return "gray"
    norm = str(status).strip().upper()
    if norm in _GREEN_STATUSES:
        return "green"
    if norm in _BLUE_STATUSES:
        return "blue"
    if norm in _PURPLE_STATUSES:
        return "purple"
    if norm in _AMBER_STATUSES:
        return "amber"
    if norm in _RED_STATUSES:
        return "red"
    return "gray"


def status_badge_html(status: str | None, display_text: str | None = None) -> str:
    """Return HTML markup for a color-coded status badge."""
    text = display_text or (str(status).strip() if status else "-")
    tone = get_status_tone(status or text)
    return f"<span class='autocare-badge autocare-badge-{tone}'>{escape(text)}</span>"


def render_status_badge(status: str | None, label: str | None = None, display_text: str | None = None) -> None:
    """Render a color-coded status badge in Streamlit."""
    badge = status_badge_html(status, display_text=display_text)
    if label:
        st.markdown(f"**{escape(label)}:** {badge}", unsafe_allow_html=True)
    else:
        st.markdown(badge, unsafe_allow_html=True)


def show_success(message: str) -> None:
    st.success(message)


def show_error(message: str) -> None:
    st.error(message)


def show_warning(message: str) -> None:
    st.warning(message)


def show_info(message: str) -> None:
    st.info(message)
