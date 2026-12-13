"""Mechanics Management page."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info, show_success
from frontend.components.tables import render_table
from frontend.utils.helpers import format_date, format_datetime, format_null, format_records
from frontend.utils.session import invalidate_dashboard_cache
from services.mechanic_service import (
    add_mechanic,
    delete_mechanic,
    get_all_mechanics,
    get_mechanic_by_id,
    update_mechanic,
)

MECHANIC_COLUMNS = (
    "mechanic_id",
    "user_id",
    "full_name",
    "phone",
    "specialization",
    "experience_years",
    "is_available",
    "joining_date",
    "created_at",
)


def render() -> None:
    """Render the Mechanics Management page."""
    render_page_header(
        "Mechanics",
        subtitle="Manage workshop technicians, specializations, and availability.",
        breadcrumb="Navigation / Mechanics",
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Mechanic",
        "View Mechanics",
        "Update Mechanic",
        "Delete Mechanic",
    ])

    with tab1:
        st.subheader("Register New Mechanic")
        with st.form("add_mechanic_form"):
            name = st.text_input("Full Name")
            phone = st.text_input("Phone Number")
            specialization = st.text_input("Specialization")
            experience = st.number_input("Experience (Years)", min_value=0, step=1)
            available = st.checkbox("Available", value=True)

            submitted = st.form_submit_button("Add Mechanic")
            if submitted:
                try:
                    mechanic_id = add_mechanic(
                        full_name=name,
                        phone=phone,
                        specialization=specialization,
                        experience_years=int(experience),
                        is_available=available,
                    )
                    invalidate_dashboard_cache()
                    show_success(f"Mechanic added! ID: {mechanic_id}")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Mechanics")
        mechanics = get_all_mechanics()
        formatted = format_records(
            mechanics,
            columns=MECHANIC_COLUMNS,
            labels={
                "mechanic_id": "Mechanic ID",
                "user_id": "User ID",
                "is_available": "Availability",
                "experience_years": "Experience (Yrs)",
            },
            bool_fields=("is_available",),
            bool_labels={"is_available": ("Available", "Unavailable")},
            date_fields=("joining_date",),
            datetime_fields=("created_at",),
        )
        if render_table(formatted, empty_message="No mechanics found."):
            st.subheader("Mechanic Profiles")
            cols = st.columns(2)
            for idx, m in enumerate(mechanics):
                status_text = "AVAILABLE" if m[6] else "UNAVAILABLE"
                with cols[idx % 2]:
                    render_detail_card(
                        f"Mechanic #{m[0]} — {format_null(m[2])}",
                        [
                            ("Phone", m[3]),
                            ("Specialization", m[4]),
                            ("Experience", f"{m[5]} yrs" if m[5] is not None else "-"),
                            ("Joining Date", format_date(m[7])),
                            ("Created At", format_datetime(m[8])),
                        ],
                        status=status_text,
                        columns=2,
                    )

    with tab3:
        st.subheader("Update Mechanic")
        mechanics = get_all_mechanics()
        if mechanics:
            mechanic_ids = [m[0] for m in mechanics]
            selected_id = st.selectbox("Select Mechanic ID", mechanic_ids)
            record = get_mechanic_by_id(selected_id)

            if record:
                with st.form("update_mechanic_form"):
                    name = st.text_input("Full Name", value=record[2])
                    phone = st.text_input("Phone", value=record[3])
                    specialization = st.text_input("Specialization", value=record[4] or "")
                    experience = st.number_input("Experience", min_value=0, value=record[5] or 0)
                    available = st.checkbox("Available", value=bool(record[6]))

                    submitted = st.form_submit_button("Update Mechanic")
                    if submitted:
                        try:
                            update_mechanic(
                                mechanic_id=selected_id,
                                full_name=name,
                                phone=phone,
                                specialization=specialization,
                                experience_years=int(experience),
                                is_available=available,
                            )
                            invalidate_dashboard_cache()
                            show_success("Mechanic updated successfully!")
                            st.rerun()
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No mechanics available.")

    with tab4:
        st.subheader("Delete Mechanic")
        mechanics = get_all_mechanics()
        if mechanics:
            mechanic_ids = [m[0] for m in mechanics]
            delete_id = st.selectbox("Select Mechanic ID", mechanic_ids, key="delete_mechanic")
            confirm = st.checkbox("Confirm deletion")

            if st.button("Delete Mechanic", disabled=not confirm):
                try:
                    delete_mechanic(delete_id)
                    invalidate_dashboard_cache()
                    show_success("Mechanic deleted successfully!")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No mechanics available.")
