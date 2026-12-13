"""Mechanic Assignments Management page."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import render_status_badge, show_error, show_info, show_success
from frontend.components.tables import render_table
from frontend.utils.helpers import format_datetime, format_records
from frontend.utils.session import get_current_user, invalidate_dashboard_cache
from services.job_service import get_all_job_cards
from services.mechanic_assignment_service import (
    VALID_ASSIGNMENT_STATUSES,
    create_assignment,
    delete_assignment,
    get_all_assignments,
    get_assignment_by_id,
    get_assignments_by_job,
    update_assignment_remarks,
    update_assignment_status,
)
from services.mechanic_service import get_all_mechanics

ASSIGNMENT_COLUMNS = (
    "assignment_id",
    "job_id",
    "mechanic_id",
    "assigned_by",
    "assigned_at",
    "started_at",
    "completed_at",
    "assignment_status",
    "remarks",
)


def _format_assignment_rows(rows):
    return format_records(
        rows,
        columns=ASSIGNMENT_COLUMNS,
        labels={
            "assignment_id": "Assignment ID",
            "job_id": "Job ID",
            "mechanic_id": "Mechanic ID",
            "assigned_by": "Assigned By",
            "assignment_status": "Status",
        },
        datetime_fields=("assigned_at", "started_at", "completed_at"),
        status_fields=("assignment_status",),
    )


def render() -> None:
    """Render the Mechanic Assignments Management page."""
    render_page_header(
        "Assignments",
        subtitle="Assign mechanics to job cards and monitor task progress.",
        breadcrumb="Navigation / Assignments",
    )
    current_user = get_current_user()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Assign Mechanic",
        "View Assignments",
        "Update Assignment",
        "Delete Assignment",
    ])

    with tab1:
        st.subheader("Assign Mechanic to Job Card")
        jobs = get_all_job_cards()
        mechanics = get_all_mechanics()

        if jobs and mechanics:
            job_ids = [j[0] for j in jobs]
            job_labels = {j[0]: f"{j[0]} - {j[3]}" for j in jobs}
            mechanic_ids = [m[0] for m in mechanics]
            mechanic_labels = {m[0]: f"{m[0]} - {m[2]}" for m in mechanics}

            with st.form("create_assignment_form"):
                selected_job = st.selectbox(
                    "Job Card",
                    job_ids,
                    format_func=lambda jid: job_labels.get(jid, str(jid)),
                )
                selected_mechanic = st.selectbox(
                    "Mechanic",
                    mechanic_ids,
                    format_func=lambda mid: mechanic_labels.get(mid, str(mid)),
                )
                remarks = st.text_area("Remarks")
                submitted = st.form_submit_button("Assign Mechanic")

                if submitted:
                    try:
                        assignment_id = create_assignment(
                            job_id=int(selected_job),
                            mechanic_id=int(selected_mechanic),
                            assigned_by=current_user["user_id"] if current_user else None,
                            remarks=remarks or None,
                        )
                        invalidate_dashboard_cache()
                        show_success(f"Assignment created! ID: {assignment_id}")
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))
        else:
            show_info("Ensure at least one job card and one mechanic exist before creating an assignment.")

    with tab2:
        st.subheader("All Mechanic Assignments")
        try:
            assignments = get_all_assignments()
            if render_table(_format_assignment_rows(assignments), empty_message="No assignments found."):
                with st.expander("Assignment Details"):
                    amap = {a[0]: a for a in assignments}
                    selected_aid = st.selectbox(
                        "Select Assignment",
                        list(amap.keys()),
                        format_func=lambda aid: f"Assignment #{aid} (Job {amap[aid][1]} → Mechanic {amap[aid][2]})",
                        key="assignment_detail_select",
                    )
                    rec = get_assignment_by_id(int(selected_aid))
                    if rec:
                        render_detail_card(
                            f"Assignment #{rec[0]}",
                            [
                                ("Assignment ID", rec[0]),
                                ("Job ID", rec[1]),
                                ("Mechanic ID", rec[2]),
                                ("Assigned By (User ID)", rec[3]),
                                ("Assigned At", format_datetime(rec[4])),
                                ("Started At", format_datetime(rec[5])),
                                ("Completed At", format_datetime(rec[6])),
                                ("Remarks", rec[8]),
                            ],
                            status=rec[7],
                        )

                search_job = st.number_input(
                    "Filter Assignments by Job ID",
                    min_value=1,
                    step=1,
                    key="assignment_job_search",
                )
                if st.button("Search Assignments by Job ID"):
                    try:
                        filtered = get_assignments_by_job(int(search_job))
                        render_table(
                            _format_assignment_rows(filtered),
                            empty_message="No assignments found for this job.",
                        )
                    except Exception as exc:
                        show_error(str(exc))
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Update Assignment Status & Remarks")
        assignments = get_all_assignments()
        if assignments:
            assignment_ids = [a[0] for a in assignments]
            selected_id = st.selectbox("Select Assignment ID", assignment_ids, key="update_assignment_id")
            record = get_assignment_by_id(selected_id)

            if record:
                render_status_badge(record[7], label="Current Status")
                status_options = sorted(VALID_ASSIGNMENT_STATUSES)
                current_status = record[7] if record[7] in status_options else status_options[0]
                new_status = st.selectbox(
                    "Assignment Status",
                    status_options,
                    index=status_options.index(current_status),
                    key="assignment_status_select",
                )
                if st.button("Update Assignment Status"):
                    try:
                        update_assignment_status(int(selected_id), new_status)
                        invalidate_dashboard_cache()
                        show_success("Assignment status updated!")
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))

                with st.form("update_assignment_remarks_form"):
                    remarks = st.text_area("Remarks", value=record[8] or "")
                    save_remarks = st.form_submit_button("Update Remarks")
                    if save_remarks:
                        try:
                            update_assignment_remarks(int(selected_id), remarks)
                            show_success("Assignment remarks updated!")
                            st.rerun()
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No assignments available.")

    with tab4:
        st.subheader("Delete Assignment")
        assignments = get_all_assignments()
        if assignments:
            assignment_ids = [a[0] for a in assignments]
            delete_id = st.selectbox("Select Assignment ID", assignment_ids, key="delete_assignment_id")
            confirm = st.checkbox("Confirm deletion", key="confirm_assignment_delete")

            if st.button("Delete Assignment", disabled=not confirm):
                try:
                    delete_assignment(int(delete_id))
                    invalidate_dashboard_cache()
                    show_success("Assignment deleted successfully!")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No assignments available.")
