"""Reusable dataframe table presentation and search filtering components."""

import streamlit as st


def render_table(data, empty_message: str = "No records found.", column_config=None) -> bool:
    """Render a dataframe when data is present, or show an info banner. Returns True if rendered."""
    if data:
        kwargs = {"width": "stretch"}
        if column_config is not None:
            kwargs["column_config"] = column_config
        st.dataframe(data, **kwargs)
        return True

    st.info(empty_message)
    return False


def filter_formatted_rows(rows: list[dict], query: str) -> list[dict]:
    """Filter formatted dict rows case-insensitively across all stringified values."""
    term = (query or "").strip().lower()
    if not term:
        return rows
    return [
        row
        for row in rows
        if any(term in str(val).lower() for val in row.values())
    ]


def render_searchable_table(
    rows: list[dict],
    *,
    search_label: str = "Search",
    search_key: str,
    empty_message: str = "No records found.",
    no_match_message: str = "No matching records found.",
) -> list[dict]:
    """Render a search box above a formatted dataframe and return the filtered rows."""
    if not rows:
        st.info(empty_message)
        return []

    query = st.text_input(search_label, key=search_key, placeholder="Type to filter records...")
    filtered = filter_formatted_rows(rows, query)
    if filtered:
        st.dataframe(filtered, width="stretch")
    else:
        st.info(no_match_message)
    return filtered
