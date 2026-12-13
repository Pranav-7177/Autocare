"""Light-themed Matplotlib visualization components for AutoCare with cached PNG rendering."""

from io import BytesIO
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

BG_FIGURE = "#FFFFFF"
BG_AXES = "#F8FAFC"
GRID_COLOR = "#E2E8F0"
TEXT_COLOR = "#0F172A"
MUTED_COLOR = "#475569"

PALETTE = {
    "blue": "#3B82F6",
    "cyan": "#06B6D4",
    "purple": "#8B5CF6",
    "emerald": "#10B981",
    "orange": "#F59E0B",
    "coral": "#EF4444",
}

STATUS_COLOR_MAP = {
    "COMPLETED": PALETTE["emerald"],
    "CLOSED": PALETTE["emerald"],
    "PAID": PALETTE["emerald"],
    "APPROVED": PALETTE["emerald"],
    "IN_STOCK": PALETTE["emerald"],
    "IN_PROGRESS": PALETTE["blue"],
    "OPEN": PALETTE["blue"],
    "ASSIGNED": PALETTE["blue"],
    "INSPECTION": PALETTE["purple"],
    "PENDING": PALETTE["orange"],
    "ESTIMATE_PENDING": PALETTE["orange"],
    "AWAITING_APPROVAL": PALETTE["orange"],
    "WAITING_FOR_PARTS": PALETTE["orange"],
    "LOW_STOCK": PALETTE["orange"],
    "PARTIALLY_PAID": PALETTE["orange"],
    "CANCELLED": PALETTE["coral"],
    "UNPAID": PALETTE["coral"],
    "OUT_OF_STOCK": PALETTE["coral"],
}


def _create_dark_figure(figsize=(8, 4.2)):
    fig, ax = plt.subplots(figsize=figsize, dpi=110)
    fig.patch.set_facecolor(BG_FIGURE)
    ax.set_facecolor(BG_AXES)
    ax.tick_params(colors=MUTED_COLOR, labelsize=9)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color(GRID_COLOR)
    ax.grid(True, linestyle="--", alpha=0.45, color=GRID_COLOR)
    ax.set_axisbelow(True)
    return fig, ax


def _style_titles(ax, title: str, xlabel: str = "", ylabel: str = "") -> None:
    ax.set_title(title, color=TEXT_COLOR, fontsize=12, fontweight="bold", pad=12, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, color=MUTED_COLOR, fontsize=9.5, labelpad=8)
    if ylabel:
        ax.set_ylabel(ylabel, color=MUTED_COLOR, fontsize=9.5, labelpad=8)


def _fig_to_png_bytes(fig) -> bytes:
    buf = BytesIO()
    try:
        fig.savefig(
            buf,
            format="png",
            dpi=110,
            bbox_inches="tight",
            pad_inches=0.16,
            facecolor=BG_FIGURE,
        )
        return buf.getvalue()
    finally:
        plt.close(fig)


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_monthly_revenue_png(data_key: tuple) -> bytes:
    months = [item[0] for item in data_key]
    revenues = np.asarray([item[1] for item in data_key], dtype=float)

    fig, ax = _create_dark_figure((8, 4.0))
    x = np.arange(len(months))
    ax.plot(x, revenues, color=PALETTE["cyan"], marker="o", linewidth=2.5, markersize=7)
    ax.fill_between(x, revenues, color=PALETTE["blue"], alpha=0.22)
    ax.set_xticks(x)
    ax.set_xticklabels(months, rotation=20, ha="right")
    for xi, val in zip(x, revenues):
        ax.annotate(
            f"₹{val:,.0f}",
            (xi, val),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            color=TEXT_COLOR,
            fontsize=8.5,
            fontweight="bold",
        )
    _style_titles(ax, "Monthly Revenue Trend", "Month", "Revenue (₹)")
    return _fig_to_png_bytes(fig)


def render_monthly_revenue_chart(monthly_rows) -> None:
    """Render a light-themed Matplotlib monthly revenue trend chart."""
    if not monthly_rows:
        st.info("No monthly revenue transactions recorded yet.")
        return

    data_key = tuple(
        (str(r["revenue_month"]), float(r["total_revenue"] or 0))
        for r in monthly_rows
    )
    st.image(_render_monthly_revenue_png(data_key), width="stretch")


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_job_status_png(data_key: tuple) -> bytes:
    raw_statuses = [item[0] for item in data_key]
    labels = [s.replace("_", " ") for s in raw_statuses]
    counts = np.asarray([item[1] for item in data_key], dtype=int)
    colors = [STATUS_COLOR_MAP.get(s.upper(), PALETTE["blue"]) for s in raw_statuses]

    fig, ax = _create_dark_figure((8, 4.0))
    x = np.arange(len(labels))
    bars = ax.bar(x, counts, color=colors, width=0.55, edgecolor="none")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_ylim(0, max(counts.max() * 1.25, 2))
    for bar, val in zip(bars, counts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.08,
            f"{val}",
            ha="center",
            va="bottom",
            color=TEXT_COLOR,
            fontsize=9,
            fontweight="bold",
        )
    _style_titles(ax, "Job Status Distribution", "Status", "Number of Jobs")
    return _fig_to_png_bytes(fig)


def render_job_status_chart(job_status_rows) -> None:
    """Render a Matplotlib bar chart of job counts colored by status."""
    if not job_status_rows:
        st.info("No job status records found.")
        return

    data_key = tuple(
        (str(r["job_status"]), int(r["total_jobs"] or 0))
        for r in job_status_rows
    )
    st.image(_render_job_status_png(data_key), width="stretch")


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_service_category_png(data_key: tuple) -> bytes:
    labels = [item[0].replace("_", " ") for item in data_key]
    counts = np.asarray([item[1] for item in data_key], dtype=int)
    cycle_colors = [PALETTE["cyan"], PALETTE["blue"], PALETTE["purple"], PALETTE["emerald"], PALETTE["orange"]]
    colors = [cycle_colors[i % len(cycle_colors)] for i in range(len(labels))]

    fig, ax = _create_dark_figure((8, max(3.5, 0.55 * len(labels) + 1.5)))
    y = np.arange(len(labels))
    bars = ax.barh(y, counts, color=colors, height=0.55)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max(counts.max() * 1.22, 2))
    for bar, val in zip(bars, counts):
        ax.text(
            bar.get_width() + 0.08,
            bar.get_y() + bar.get_height() / 2,
            f"{val}",
            va="center",
            color=TEXT_COLOR,
            fontsize=9,
            fontweight="bold",
        )
    _style_titles(ax, "Service Category Distribution", "Total Jobs", "Service Type")
    return _fig_to_png_bytes(fig)


def render_service_category_chart(popular_services_rows) -> None:
    """Render a Matplotlib horizontal bar chart for service category distribution."""
    if not popular_services_rows:
        st.info("No service category data available.")
        return

    data_key = tuple(
        (str(r["service_type"] or "Unspecified"), int(r["total_jobs"] or 0))
        for r in popular_services_rows
    )
    st.image(_render_service_category_png(data_key), width="stretch")


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_inventory_stock_png(data_key: tuple) -> bytes:
    labels = [item[0] for item in data_key]
    stock = np.asarray([item[1] for item in data_key], dtype=int)
    minimums = np.asarray([item[2] for item in data_key], dtype=int)
    bar_colors = [
        PALETTE["coral"] if s <= 0 else (PALETTE["orange"] if s <= m else PALETTE["emerald"])
        for s, m in zip(stock, minimums)
    ]

    fig, ax = _create_dark_figure((8, max(4.0, 0.42 * len(labels) + 1.4)))
    y = np.arange(len(labels))
    ax.barh(y - 0.18, stock, height=0.35, color=bar_colors, label="Current Stock")
    ax.barh(y + 0.18, minimums, height=0.35, color=MUTED_COLOR, alpha=0.55, label="Minimum Level")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.legend(facecolor=BG_FIGURE, edgecolor=GRID_COLOR, labelcolor=TEXT_COLOR, fontsize=8.5)
    _style_titles(ax, "Inventory Stock vs. Minimum Threshold", "Units", "Spare Part")
    return _fig_to_png_bytes(fig)


def render_inventory_stock_chart(inventory_rows) -> None:
    """Render a Matplotlib chart comparing current stock against minimum thresholds."""
    if not inventory_rows:
        st.info("No inventory data available.")
        return

    sorted_rows = sorted(
        inventory_rows,
        key=lambda r: int(r["stock_quantity"] or 0),
    )[:12]
    data_key = tuple(
        (str(r["part_name"]), int(r["stock_quantity"] or 0), int(r["minimum_stock"] or 0))
        for r in sorted_rows
    )
    st.image(_render_inventory_stock_png(data_key), width="stretch")


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_parts_consumption_png(data_key: tuple) -> bytes:
    labels = [item[0] for item in data_key]
    qtys = np.asarray([item[1] for item in data_key], dtype=int)

    fig, ax = _create_dark_figure((8, max(3.6, 0.48 * len(labels) + 1.4)))
    y = np.arange(len(labels))
    bars = ax.barh(y, qtys, color=PALETTE["purple"], height=0.55)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max(qtys.max() * 1.22, 2))
    for bar, val in zip(bars, qtys):
        ax.text(
            bar.get_width() + 0.08,
            bar.get_y() + bar.get_height() / 2,
            f"{val}",
            va="center",
            color=TEXT_COLOR,
            fontsize=9,
            fontweight="bold",
        )
    _style_titles(ax, "Parts Consumption Analysis", "Units Consumed", "Spare Part")
    return _fig_to_png_bytes(fig)


def render_parts_consumption_chart(parts_df: pd.DataFrame) -> None:
    """Render a Matplotlib chart for spare parts consumption quantities."""
    if parts_df is None or parts_df.empty:
        st.info("No spare parts consumption recorded on job cards yet.")
        return

    top_df = parts_df.head(10)
    data_key = tuple(
        (str(name), int(qty))
        for name, qty in zip(top_df["Part Name"].tolist(), top_df["Total Quantity"].tolist())
    )
    st.image(_render_parts_consumption_png(data_key), width="stretch")


@st.cache_data(ttl=300, max_entries=64, show_spinner=False)
def _render_service_performance_png(data_key: tuple) -> bytes:
    names = [item[0] for item in data_key]
    completed = np.asarray([item[1] for item in data_key], dtype=int)
    in_progress = np.asarray([item[2] for item in data_key], dtype=int)
    pending = np.asarray([item[3] for item in data_key], dtype=int)

    fig, ax = _create_dark_figure((8, max(3.6, 0.55 * len(names) + 1.4)))
    y = np.arange(len(names))
    ax.barh(y, completed, color=PALETTE["emerald"], height=0.52, label="Completed")
    ax.barh(y, in_progress, left=completed, color=PALETTE["blue"], height=0.52, label="In Progress")
    ax.barh(y, pending, left=completed + in_progress, color=PALETTE["orange"], height=0.52, label="Pending")
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.legend(facecolor=BG_FIGURE, edgecolor=GRID_COLOR, labelcolor=TEXT_COLOR, fontsize=8.5)
    _style_titles(ax, "Mechanic Service Performance", "Assignments", "Mechanic")
    return _fig_to_png_bytes(fig)


def render_service_performance_chart(mechanic_rows) -> None:
    """Render a Matplotlib stacked bar chart of mechanic assignment performance."""
    if not mechanic_rows:
        st.info("No mechanic performance data available.")
        return

    data_key = tuple(
        (
            str(r["mechanic_name"] or f"Mechanic {r['mechanic_id']}"),
            int(r["completed_jobs"] or 0),
            int(r["in_progress_jobs"] or 0),
            int(r["pending_jobs"] or 0),
        )
        for r in mechanic_rows
    )
    st.image(_render_service_performance_png(data_key), width="stretch")


def clear_chart_cache() -> None:
    """Clear cached chart image renders."""
    for fn in (
        _render_monthly_revenue_png,
        _render_job_status_png,
        _render_service_category_png,
        _render_inventory_stock_png,
        _render_parts_consumption_png,
        _render_service_performance_png,
    ):
        fn.clear()
