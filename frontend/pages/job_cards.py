"""Job Card Management page with Pandas search/sort, status indicators, and spare parts usage."""

from decimal import Decimal
import streamlit as st

from frontend.components.cards import render_detail_card, render_kpi_row
from frontend.components.navbar import render_page_header
from frontend.components.notifications import (
    render_status_badge,
    show_error,
    show_info,
    show_success,
    show_warning,
)
from frontend.components.tables import render_searchable_table, render_table
from frontend.config import SERVICE_TYPES
from frontend.utils.helpers import (
    format_currency,
    format_date,
    format_datetime,
    format_null,
    records_to_dataframe,
)
from frontend.utils.session import get_current_user, invalidate_dashboard_cache
from services.inventory_service import add_part_to_job, get_all_parts, get_parts_used_by_job
from services.job_service import (
    VALID_JOB_STATUSES,
    create_job_card,
    get_all_job_cards,
    get_job_by_id,
    update_job_card,
    update_job_status,
)

JOB_CARD_COLUMNS = (
    "job_id",
    "vehicle_id",
    "created_by",
    "job_number",
    "customer_complaint",
    "service_type",
    "odometer_reading",
    "job_status",
    "check_in_date",
    "expected_delivery_date",
    "actual_delivery_date",
    "notes",
    "created_at",
    "updated_at",
)


def render() -> None:
    """Render the Job Card Management page."""
    render_page_header(
        "Job Cards",
        subtitle="Create, track, and update vehicle service job cards.",
        breadcrumb="Navigation / Job Cards",
    )
    current_user = get_current_user()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "➕ Create Job",
        "📋 View Jobs",
        "🔄 Update Status",
        "✏️ Edit Job",
        "🔩 Parts Used",
    ])

    with tab1:
        st.subheader("Create New Job Card")
        with st.form("create_job_form"):
            vehicle_id = st.number_input("Vehicle ID", min_value=1, step=1)
            complaint = st.text_area("Customer Complaint")
            service = st.selectbox("Service Type", SERVICE_TYPES)
            odometer = st.number_input("Odometer Reading", min_value=0, step=1)
            delivery = st.date_input("Expected Delivery Date")
            notes = st.text_area("Additional Notes")

            submit = st.form_submit_button("Create Job Card")
            if submit:
                try:
                    result = create_job_card(
                        int(vehicle_id),
                        complaint,
                        service,
                        int(odometer),
                        delivery,
                        created_by=current_user["user_id"] if current_user else None,
                        notes=notes,
                    )
                    show_success(f"Job created! ID: {result[0]}, Job Number: {result[1]}")
                    invalidate_dashboard_cache()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Job Cards")
        try:
            jobs = get_all_job_cards()
            status_filter = st.selectbox(
                "Filter by Status",
                ["ALL"] + sorted(VALID_JOB_STATUSES),
                key="job_status_filter",
            )
            filtered_jobs = [
                j for j in jobs if status_filter == "ALL" or j[7] == status_filter
            ]
            df = records_to_dataframe(
                filtered_jobs,
                columns=JOB_CARD_COLUMNS,
                labels={
                    "job_id": "Job ID",
                    "vehicle_id": "Vehicle ID",
                    "created_by": "Created By",
                    "job_number": "Job Number",
                    "job_status": "Status",
                    "check_in_date": "Check-In Date",
                    "expected_delivery_date": "Expected Delivery",
                    "actual_delivery_date": "Actual Delivery",
                },
                date_fields=("expected_delivery_date",),
                datetime_fields=("check_in_date", "actual_delivery_date", "created_at", "updated_at"),
                status_fields=("job_status",),
                exclude_fields=("created_at", "updated_at"),
            )
            shown = render_searchable_table(
                df,
                search_label="Search Job Cards (Job Number, Complaint, Service Type)",
                search_key="job_cards_search",
                empty_message="No job cards available.",
                sort_options=["Job ID", "Job Number", "Status", "Service Type"],
            )
            if not shown.empty:
                show_success(f"Total Job Cards Shown: {len(shown)}")

            if jobs:
                with st.expander("Detailed Job Card Information"):
                    job_map = {j[0]: j for j in jobs}
                    selected_jid = st.selectbox(
                        "Select Job Card",
                        list(job_map.keys()),
                        format_func=lambda jid: f"{jid} - {job_map[jid][3]}",
                        key="job_detail_select",
                    )
                    detail = get_job_by_id(int(selected_jid))
                    if detail:
                        render_detail_card(
                            f"Job Card {format_null(detail[3])}",
                            [
                                ("Job ID", detail[0]),
                                ("Vehicle ID", detail[1]),
                                ("Created By (User ID)", detail[2]),
                                ("Service Type", detail[5]),
                                ("Odometer Reading", f"{detail[6]:,} km" if detail[6] is not None else "-"),
                                ("Check-In Date", format_datetime(detail[8])),
                                ("Expected Delivery Date", format_date(detail[9])),
                                ("Actual Delivery Date", format_datetime(detail[10])),
                                ("Customer Complaint", detail[4]),
                                ("Notes", detail[11]),
                            ],
                            status=detail[7],
                        )
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Update Job Status")
        job_id = st.number_input("Job ID", min_value=1, step=1, key="status_job_id")
        current_job = None
        try:
            current_job = get_job_by_id(int(job_id))
        except Exception:
            current_job = None
        if current_job:
            render_status_badge(current_job[7], label="Current Status")

        new_status = st.selectbox("Select New Status", sorted(VALID_JOB_STATUSES))

        if st.button("Update Status"):
            try:
                result = update_job_status(int(job_id), new_status)
                invalidate_dashboard_cache()
                show_success(f"Job {result} status updated to {new_status}")
            except Exception as exc:
                show_error(str(exc))

    with tab4:
        st.subheader("Edit Job Card")
        edit_id = st.number_input("Enter Job ID", min_value=1, step=1, key="edit_job_id")

        if st.button("Find Job"):
            try:
                job = get_job_by_id(int(edit_id))
                if job:
                    st.session_state["edit_job"] = job
                else:
                    show_warning("Job card not found.")
            except Exception as exc:
                show_error(str(exc))

        job = st.session_state.get("edit_job")
        if job and job[0] == edit_id:
            show_info("Job card found. Enter the updated details.")
            with st.form("edit_job_form"):
                complaint = st.text_area("Customer Complaint", value=job[4] or "")
                service = st.text_input("Service Type", value=job[5] or "")
                odometer = st.number_input("Odometer Reading", min_value=0, value=int(job[6] or 0))
                delivery = st.date_input("Expected Delivery Date", value=job[9])
                notes = st.text_area("Notes", value=job[11] or "")

                save = st.form_submit_button("Save Changes")
                if save:
                    try:
                        update_job_card(
                            int(edit_id),
                            complaint,
                            service,
                            int(odometer),
                            delivery,
                            notes,
                        )
                        invalidate_dashboard_cache()
                        show_success("Job card updated!")
                        st.session_state.pop("edit_job", None)
                    except Exception as exc:
                        show_error(str(exc))

    with tab5:
        st.subheader("Add Spare Parts to Job Card")
        jobs = get_all_job_cards()
        parts = get_all_parts()

        if jobs and parts:
            job_map = {j[0]: j for j in jobs}
            part_map = {p["part_id"]: p for p in parts}

            selected_job = st.selectbox(
                "Select Job Card",
                list(job_map.keys()),
                format_func=lambda jid: f"{jid} - {job_map[jid][3]}",
                key="parts_used_job_select",
            )
            render_status_badge(job_map[selected_job][7], label="Selected Job Status")

            with st.form("add_part_used_form"):
                selected_part = st.selectbox(
                    "Select Spare Part",
                    list(part_map.keys()),
                    format_func=lambda pid: (
                        f"{part_map[pid]['part_code']} - {part_map[pid]['part_name']}"
                    ),
                    key="parts_used_part_select",
                )
                st.caption(
                    f"Available Stock: {part_map[selected_part]['stock_quantity']} · "
                    f"Unit Price: {format_currency(part_map[selected_part]['unit_price'])}"
                )
                qty = st.number_input("Quantity Used", min_value=1, step=1, key="parts_used_qty")
                part_remarks = st.text_input("Remarks (optional)", key="parts_used_remarks")
                add_part_btn = st.form_submit_button("Add Spare Part to Job")

                if add_part_btn:
                    try:
                        usage_id = add_part_to_job(
                            job_id=int(selected_job),
                            part_id=int(selected_part),
                            quantity=int(qty),
                            remarks=part_remarks or None,
                        )
                        invalidate_dashboard_cache()
                        show_success(f"Part recorded (Usage ID: {usage_id}) and inventory stock deducted!")
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))

            st.subheader("Spare Parts Recorded on Selected Job")
            used_rows = get_parts_used_by_job(int(selected_job))
            if used_rows:
                total_parts_val = sum((Decimal(str(r["total_price"] or 0)) for r in used_rows), Decimal("0.00"))
                total_units = sum(int(r["quantity"] or 0) for r in used_rows)
                render_kpi_row([
                    ("Line Items", len(used_rows)),
                    ("Total Units Used", total_units),
                    ("Total Parts Cost", format_currency(total_parts_val)),
                ])
                used_df = records_to_dataframe(
                    used_rows,
                    labels={"usage_id": "Usage ID", "job_id": "Job ID", "part_id": "Part ID"},
                    currency_fields=("unit_price", "total_price"),
                    datetime_fields=("used_at",),
                )
                render_table(used_df)
            else:
                show_info("No spare parts recorded for this job card yet.")
        else:
            show_info("Ensure at least one job card and one spare part exist.")
