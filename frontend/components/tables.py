"""Reusable Pandas dataframe table presentation, sorting, and search filtering components."""

import pandas as pd
import streamlit as st


def _as_dataframe(data) -> pd.DataFrame:
    if isinstance(data, pd.DataFrame):
        df = data.copy()
    elif not data:
        return pd.DataFrame()
    else:
        df = pd.DataFrame(data)

    for col in df.columns:
        if df[col].dtype == "object":
            types = {type(v) for v in df[col].dropna()}
            if len(types) > 1 and str in types:
                df[col] = df[col].astype(str)
    return df


def render_table(data, empty_message: str = "No records found.", column_config=None) -> bool:
    """Render a Pandas dataframe cleanly when data is present, or show an info banner."""
    df = _as_dataframe(data)
    if not df.empty:
        kwargs = {"width": "stretch", "hide_index": True}
        if column_config is not None:
            kwargs["column_config"] = column_config
        st.dataframe(df, **kwargs)
        return True

    st.info(empty_message)
    return False


def filter_dataframe(df: pd.DataFrame, query: str) -> pd.DataFrame:
    """Filter a Pandas DataFrame case-insensitively across all columns."""
    term = (query or "").strip().lower()
    if df.empty or not term:
        return df

    mask = df.astype(str).apply(lambda col: col.str.lower().str.contains(term, regex=False, na=False)).any(axis=1)
    return df.loc[mask]


def render_searchable_table(
    data,
    *,
    search_label: str = "Search",
    search_key: str,
    empty_message: str = "No records found.",
    no_match_message: str = "No matching records found.",
    sort_options: list[str] | None = None,
) -> pd.DataFrame:
    """Render search and optional sorting controls over a Pandas DataFrame."""
    df = _as_dataframe(data)
    if df.empty:
        st.info(empty_message)
        return df

    if sort_options:
        valid_cols = [c for c in sort_options if c in df.columns]
    else:
        valid_cols = []

    if valid_cols:
        col_search, col_sort, col_dir = st.columns([2.2, 1.2, 0.8])
        with col_search:
            query = st.text_input(search_label, key=search_key, placeholder="Type to search...")
        with col_sort:
            sort_col = st.selectbox("Sort By", ["Default"] + valid_cols, key=f"{search_key}_sort")
        with col_dir:
            ascending = st.selectbox("Order", ["Asc", "Desc"], key=f"{search_key}_order") == "Asc"
    else:
        query = st.text_input(search_label, key=search_key, placeholder="Type to search...")
        sort_col = "Default"
        ascending = True

    filtered = filter_dataframe(df, query)
    if sort_col != "Default" and sort_col in filtered.columns and not filtered.empty:
        filtered = filtered.sort_values(by=sort_col, ascending=ascending, kind="mergesort")

    if not filtered.empty:
        st.dataframe(filtered, width="stretch", hide_index=True)
    else:
        st.info(no_match_message)
    return filtered
