"""Reusable KPI, gradient card, and detail card components."""

from html import escape
import streamlit as st

from frontend.components.notifications import render_status_badge, status_badge_html
from frontend.utils.helpers import format_null
from frontend.utils.session import get_navigation_page


def render_kpi_row(metrics: list[tuple[str, object]]) -> None:
    """Render a horizontal row of st.metric cards from (label, value) pairs."""
    if not metrics:
        return
    columns = st.columns(len(metrics))
    for col, (label, value) in zip(columns, metrics):
        col.metric(label, value)


def render_modern_kpi_grid(cards: list[dict], columns_per_row: int = 4) -> None:
    """Render modern gradient KPI cards with icons, subtitles, and optional page navigation."""
    if not cards:
        return

    for start in range(0, len(cards), columns_per_row):
        row_cards = cards[start : start + columns_per_row]
        cols = st.columns(len(row_cards))
        for col, card in zip(cols, row_cards):
            accent = card.get("accent", "blue")
            label = escape(str(card.get("label", "")))
            value = escape(str(card.get("value", "-")))
            subtitle = escape(str(card.get("subtitle", "")))
            icon = escape(str(card.get("icon", "📊")))
            nav_target = card.get("nav_target")
            nav_label = card.get("nav_label", "Open")
            card_key = card.get("key", f"kpi_{label}_{start}")

            with col:
                st.markdown(
                    f"""
                    <div class="autocare-kpi-card autocare-kpi-{escape(accent)}">
                        <div class="autocare-kpi-top">
                            <span class="autocare-kpi-label">{label}</span>
                            <span class="autocare-kpi-icon">{icon}</span>
                        </div>
                        <div class="autocare-kpi-value">{value}</div>
                        <div class="autocare-kpi-sub">{subtitle}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if nav_target:
                    target_page = get_navigation_page(nav_target)
                    if target_page is not None:
                        if st.button(f"{nav_label} →", key=f"nav_{card_key}", width="stretch"):
                            st.switch_page(target_page)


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
