"""Reusable KPI, profile detail, and invoice presentation card components."""

from html import escape
import streamlit as st

from frontend.components.notifications import render_status_badge, status_badge_html
from frontend.utils.helpers import format_null


def render_kpi_row(metrics: list[tuple[str, object]]) -> None:
    """Render a horizontal row of st.metric cards from (label, value) pairs."""
    if not metrics:
        return
    columns = st.columns(len(metrics))
    for col, (label, value) in zip(columns, metrics):
        col.metric(label, value)


def render_detail_card(
    title: str,
    fields: list[tuple[str, object]],
    *,
    status: str | None = None,
    columns: int = 2,
) -> None:
    """Render a structured key-value detail card instead of raw Python dicts/JSON."""
    header_html = f"<div class='autocare-card-title'>{escape(title)}"
    if status:
        header_html += f" &nbsp; {status_badge_html(status)}"
    header_html += "</div>"

    with st.container(border=True):
        st.markdown(header_html, unsafe_allow_html=True)
        col_count = max(1, min(columns, len(fields))) if fields else 1
        cols = st.columns(col_count)
        for idx, (label, value) in enumerate(fields):
            display_val = format_null(value)
            with cols[idx % col_count]:
                st.markdown(
                    f"<div class='autocare-kv-label'>{escape(str(label))}</div>"
                    f"<div class='autocare-kv-value'>{escape(str(display_val))}</div>",
                    unsafe_allow_html=True,
                )


def render_status_summary(label: str, status: str | None) -> None:
    """Render a concise labeled status badge row."""
    render_status_badge(status, label=label)
