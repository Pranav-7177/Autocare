"""Reusable interactive chart rendering components using Altair."""

import altair as alt
import pandas as pd
import streamlit as st


def render_bar_chart(
    chart_data: dict,
    *,
    x_label: str = "Category",
    y_label: str = "Count",
    title: str | None = None,
) -> None:
    """Render an interactive Altair bar chart when mapping data is non-empty."""
    if not chart_data:
        return

    df = pd.DataFrame(
        [{"category": str(k), "value": v} for k, v in chart_data.items()]
    )
    chart = (
        alt.Chart(df, title=title or "")
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("category:N", title=x_label, sort="-y"),
            y=alt.Y("value:Q", title=y_label),
            color=alt.Color("category:N", legend=None),
            tooltip=[
                alt.Tooltip("category:N", title=x_label),
                alt.Tooltip("value:Q", title=y_label),
            ],
        )
        .properties(height=320)
        .interactive()
    )
    st.altair_chart(chart, width="stretch")


def render_line_chart(
    chart_data: dict,
    *,
    x_label: str = "Period",
    y_label: str = "Amount (₹)",
    title: str | None = None,
) -> None:
    """Render an interactive Altair line chart when mapping data is non-empty."""
    if not chart_data:
        return

    df = pd.DataFrame(
        [{"period": str(k), "value": float(v)} for k, v in chart_data.items()]
    )
    chart = (
        alt.Chart(df, title=title or "")
        .mark_line(point=True)
        .encode(
            x=alt.X("period:N", title=x_label),
            y=alt.Y("value:Q", title=y_label),
            tooltip=[
                alt.Tooltip("period:N", title=x_label),
                alt.Tooltip("value:Q", title=y_label, format=",.2f"),
            ],
        )
        .properties(height=320)
        .interactive()
    )
    st.altair_chart(chart, width="stretch")
