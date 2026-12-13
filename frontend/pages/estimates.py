"""Estimate Management & Customer Approvals page."""

import streamlit as st

from frontend.components.cards import render_detail_card, render_kpi_row
from frontend.components.navbar import render_page_header
from frontend.components.notifications import render_status_badge, show_error, show_info, show_success
from frontend.components.tables import render_searchable_table, render_table
from frontend.config import ESTIMATE_STATUSES
from frontend.utils.helpers import (
    compute_numeric_stats,
    format_currency,
    format_date,
    format_datetime,
    format_null,
    records_to_dataframe,
)
from frontend.utils.session import invalidate_dashboard_cache
from services.approval_service import (
    VALID_DECISIONS,
    create_approval,
    get_all_approvals,
    get_approvals_by_estimate,
)
from services.estimate_service import (
    create_repair_estimate,
    delete_repair_estimate,
    get_all_estimates,
    get_estimate_by_id,
    get_estimates_by_job,
    update_estimate_status,
    update_repair_estimate,
)


def _estimates_df(rows):
    return records_to_dataframe(
        rows,
        labels={
            "estimate_id": "Estimate ID",
            "job_id": "Job ID",
            "total_estimated_cost": "Total Cost",
            "estimate_status": "Status",
        },
        currency_fields=("labour_cost", "parts_cost", "other_charges", "tax_amount", "total_estimated_cost"),
        date_fields=("valid_until",),
        datetime_fields=("prepared_at",),
        status_fields=("estimate_status",),
    )


def _approvals_df(rows):
    return records_to_dataframe(
        rows,
        labels={
            "approval_id": "Approval ID",
            "estimate_id": "Estimate ID",
            "approved_amount": "Approved Amount",
            "decision_date": "Decision Date",
        },
        currency_fields=("approved_amount",),
        datetime_fields=("decision_date",),
        status_fields=("decision",),
    )


def render() -> None:
    """Render the Estimate Management page."""
    render_page_header(
        "Estimates",
        subtitle="Prepare repair cost estimates, itemized breakdowns, and customer approvals.",
        breadcrumb="Navigation / Estimates",
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Add Estimate",
        "View Estimates",
        "Customer Approvals",
        "Update Estimate",
        "Delete Estimate",
    ])

    with tab1:
        st.subheader("Create New Estimate")
        with st.form("add_estimate_form"):
            job_id = st.number_input("Job ID", min_value=1, step=1)
            labour_cost = st.number_input("Labour Cost", min_value=0.0)
            parts_cost = st.number_input("Parts Cost", min_value=0.0)
            other_charges = st.number_input("Other Charges", min_value=0.0)
            tax_amount = st.number_input("Tax Amount", min_value=0.0)
            valid_until = st.date_input("Valid Until")
            notes = st.text_area("Notes")

            submitted = st.form_submit_button("Create Estimate")
            if submitted:
                try:
                    estimate_id = create_repair_estimate(
                        job_id=int(job_id),
                        labour_cost=labour_cost,
                        parts_cost=parts_cost,
                        other_charges=other_charges,
                        tax_amount=tax_amount,
                        valid_until=valid_until,
                        notes=notes or None,
                    )
                    show_success(f"Estimate created! ID: {estimate_id}")
                    invalidate_dashboard_cache()
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Repair Estimates")
        estimates = get_all_estimates()
        if estimates:
            est_stats = compute_numeric_stats([e["total_estimated_cost"] for e in estimates])
            render_kpi_row([
                ("Total Estimates", est_stats["count"]),
                ("Total Estimated Value", format_currency(est_stats["total"])),
                ("Average Estimate", format_currency(est_stats["mean"])),
                ("Highest Estimate", format_currency(est_stats["max"])),
            ])

            render_searchable_table(
                _estimates_df(estimates),
                search_label="Search Estimates (Estimate Number, Status)",
                search_key="estimates_table_search",
                sort_options=["Estimate ID", "Job ID", "Status"],
            )

            with st.expander("Itemized Estimate Breakdown", expanded=True):
                emap = {e["estimate_id"]: e for e in estimates}
                selected_eid = st.selectbox(
                    "Select Estimate to Inspect",
                    list(emap.keys()),
                    format_func=lambda eid: f"{emap[eid]['estimate_number']} (ID: {eid})",
                    key="estimate_detail_select",
                )
                est = get_estimate_by_id(selected_eid)
                if est:
                    render_detail_card(
                        f"Estimate {format_null(est['estimate_number'])}",
                        [
                            ("Estimate ID", est["estimate_id"]),
                            ("Job ID", est["job_id"]),
                            ("Prepared At", format_datetime(est["prepared_at"])),
                            ("Valid Until", format_date(est["valid_until"])),
                            ("Notes", est["notes"]),
                        ],
                        status=est["estimate_status"],
                    )
                    breakdown_rows = [
                        {"Component": "Labour", "Amount": format_currency(est["labour_cost"])},
                        {"Component": "Parts", "Amount": format_currency(est["parts_cost"])},
                        {"Component": "Other Charges", "Amount": format_currency(est["other_charges"])},
                        {"Component": "Tax", "Amount": format_currency(est["tax_amount"])},
                        {"Component": "Total Estimated Cost", "Amount": format_currency(est["total_estimated_cost"])},
                    ]
                    render_table(breakdown_rows)

            search_job = st.number_input(
                "Search by Job ID",
                min_value=1,
                step=1,
                key="estimate_job_search",
            )
            if st.button("Search Estimates"):
                try:
                    records = get_estimates_by_job(int(search_job))
                    render_table(_estimates_df(records), empty_message="No estimates found.")
                except Exception as exc:
                    show_error(str(exc))

            st.subheader("Update Estimate Status")
            estimate_ids = [e["estimate_id"] for e in estimates]
            status_id = st.selectbox("Select Estimate ID", estimate_ids, key="status_estimate_id")
            current_est = next((e for e in estimates if e["estimate_id"] == status_id), None)
            if current_est:
                render_status_badge(current_est["estimate_status"], label="Current Status")
            new_status = st.selectbox("New Status", ESTIMATE_STATUSES)

            if st.button("Update Status"):
                try:
                    result = update_estimate_status(status_id, new_status)
                    if result:
                        invalidate_dashboard_cache()
                        show_success("Estimate status updated!")
                        st.rerun()
                    else:
                        show_error("Estimate not found.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No estimates found.")

    with tab3:
        st.subheader("Record Customer Estimate Approval")
        estimates = get_all_estimates()
        if estimates:
            emap = {e["estimate_id"]: e for e in estimates}
            target_eid = st.selectbox(
                "Select Estimate",
                list(emap.keys()),
                format_func=lambda eid: f"{emap[eid]['estimate_number']} (ID: {eid})",
                key="approval_estimate_select",
            )
            selected_est = emap[target_eid]
            st.caption(f"Estimated Total: {format_currency(selected_est['total_estimated_cost'])}")
            render_status_badge(selected_est["estimate_status"], label="Estimate Status")

            with st.form("record_approval_form"):
                decision = st.selectbox("Customer Decision", sorted(VALID_DECISIONS), key="approval_decision")
                approved_amount = st.number_input(
                    "Approved Amount (₹)",
                    min_value=0.0,
                    value=float(selected_est["total_estimated_cost"] or 0),
                    key="approval_amount_input",
                )
                customer_remarks = st.text_area("Customer Remarks", key="approval_remarks_input")
                submit_approval = st.form_submit_button("Submit Customer Decision")

                if submit_approval:
                    try:
                        approval_id = create_approval(
                            estimate_id=int(target_eid),
                            decision=decision,
                            customer_remarks=customer_remarks or None,
                            approved_amount=approved_amount if decision == "APPROVED" else None,
                        )
                        show_success(f"Customer decision recorded! Approval ID: {approval_id}")
                        invalidate_dashboard_cache()
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))

            st.subheader("Approval History for Selected Estimate")
            est_approvals = get_approvals_by_estimate(int(target_eid))
            render_table(_approvals_df(est_approvals), empty_message="No approvals recorded for this estimate yet.")

            st.subheader("All Customer Approvals")
            render_table(_approvals_df(get_all_approvals()), empty_message="No customer approvals recorded yet.")
        else:
            show_info("Create an estimate before recording customer approvals.")

    with tab4:
        st.subheader("Update Estimate Details")
        estimates = get_all_estimates()
        if estimates:
            estimate_ids = [e["estimate_id"] for e in estimates]
            selected_id = st.selectbox("Select Estimate ID", estimate_ids, key="update_estimate_id")
            record = get_estimate_by_id(selected_id)

            if record:
                with st.form("update_estimate_form"):
                    labour_cost = st.number_input(
                        "Labour Cost", min_value=0.0, value=float(record["labour_cost"])
                    )
                    parts_cost = st.number_input(
                        "Parts Cost", min_value=0.0, value=float(record["parts_cost"])
                    )
                    other_charges = st.number_input(
                        "Other Charges", min_value=0.0, value=float(record["other_charges"])
                    )
                    tax_amount = st.number_input(
                        "Tax Amount", min_value=0.0, value=float(record["tax_amount"])
                    )
                    valid_until = st.date_input("Valid Until", value=record["valid_until"])
                    notes = st.text_area("Notes", value=record["notes"] or "")

                    submitted = st.form_submit_button("Update Estimate")
                    if submitted:
                        try:
                            result = update_repair_estimate(
                                estimate_id=selected_id,
                                labour_cost=labour_cost,
                                parts_cost=parts_cost,
                                other_charges=other_charges,
                                tax_amount=tax_amount,
                                valid_until=valid_until,
                                notes=notes or None,
                            )
                            if result:
                                invalidate_dashboard_cache()
                                show_success("Estimate updated successfully!")
                                st.rerun()
                            else:
                                show_error("Estimate not found.")
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No estimates available.")

    with tab5:
        st.subheader("Delete Estimate")
        estimates = get_all_estimates()
        if estimates:
            estimate_ids = [e["estimate_id"] for e in estimates]
            delete_id = st.selectbox("Select Estimate ID", estimate_ids, key="delete_estimate")
            confirm = st.checkbox("Confirm deletion")

            if st.button("Delete Estimate", disabled=not confirm):
                try:
                    result = delete_repair_estimate(delete_id)
                    if result:
                        invalidate_dashboard_cache()
                        show_success("Estimate deleted successfully!")
                        st.rerun()
                    else:
                        show_error("Estimate not found.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No estimates available.")
