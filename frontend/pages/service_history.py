"""Service History lookup page."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info
from frontend.components.tables import render_table
from frontend.utils.helpers import format_date, format_datetime, format_null, format_records
from services.customer_service import get_all_customers
from services.job_service import get_all_job_cards
from services.service_history_service import (
    get_customer_service_history,
    get_job_billing_history,
    get_job_inspection_history,
    get_job_mechanic_history,
    get_job_parts_history,
    get_job_service_details,
    get_vehicle_service_history,
)
from services.vehicle_service import get_all_vehicles


def render() -> None:
    """Render the Service History lookup page."""
    render_page_header(
        "📜 Service History",
        subtitle="Inspect complete service, inspection, mechanic, parts, and billing history",
        breadcrumb="AutoCare / Service History",
    )

    tab1, tab2, tab3 = st.tabs([
        "Vehicle History",
        "Customer History",
        "Job Card Timeline",
    ])

    with tab1:
        st.subheader("Vehicle Service History")
        vehicles = get_all_vehicles()
        if vehicles:
            vehicle_ids = [v[0] for v in vehicles]
            vehicle_labels = {v[0]: f"{v[0]} - {v[2]} ({v[3]} {v[4]})" for v in vehicles}
            selected_vehicle = st.selectbox(
                "Select Vehicle",
                vehicle_ids,
                format_func=lambda vid: vehicle_labels.get(vid, str(vid)),
                key="history_vehicle_select",
            )
            if st.button("Load Vehicle History"):
                try:
                    rows = get_vehicle_service_history(int(selected_vehicle))
                    formatted = format_records(
                        rows,
                        date_fields=("expected_delivery_date",),
                        datetime_fields=("check_in_date", "actual_delivery_date"),
                        status_fields=("job_status",),
                    )
                    render_table(formatted, empty_message="No service history found for this vehicle.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No vehicles available.")

    with tab2:
        st.subheader("Customer Service History")
        customers = get_all_customers()
        if customers:
            customer_ids = [c[0] for c in customers]
            customer_labels = {c[0]: f"{c[0]} - {c[1]} ({c[2]})" for c in customers}
            selected_customer = st.selectbox(
                "Select Customer",
                customer_ids,
                format_func=lambda cid: customer_labels.get(cid, str(cid)),
                key="history_customer_select",
            )
            if st.button("Load Customer History"):
                try:
                    rows = get_customer_service_history(int(selected_customer))
                    formatted = format_records(
                        rows,
                        datetime_fields=("check_in_date", "actual_delivery_date"),
                        status_fields=("job_status",),
                    )
                    render_table(formatted, empty_message="No service history found for this customer.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No customers available.")

    with tab3:
        st.subheader("Complete Job Card Timeline")
        jobs = get_all_job_cards()
        if jobs:
            job_ids = [j[0] for j in jobs]
            job_labels = {j[0]: f"{j[0]} - {j[3]} ({j[7]})" for j in jobs}
            selected_job = st.selectbox(
                "Select Job Card",
                job_ids,
                format_func=lambda jid: job_labels.get(jid, str(jid)),
                key="history_job_select",
            )
            if st.button("Load Job Details"):
                try:
                    jid = int(selected_job)
                    details = get_job_service_details(jid)
                    if details:
                        render_detail_card(
                            f"Job {format_null(details.get('job_number'))} — Vehicle & Customer Summary",
                            [
                                ("Job ID", details.get("job_id")),
                                ("Customer", details.get("customer_name")),
                                ("Phone", details.get("customer_phone")),
                                ("Email", details.get("customer_email")),
                                ("Vehicle", f"{format_null(details.get('registration_number'))} ({format_null(details.get('make'))} {format_null(details.get('model'))})"),
                                ("Fuel Type", details.get("fuel_type")),
                                ("Service Type", details.get("service_type")),
                                ("Odometer", f"{details['odometer_reading']:,} km" if details.get("odometer_reading") is not None else "-"),
                                ("Check-In Date", format_datetime(details.get("check_in_date"))),
                                ("Expected Delivery", format_date(details.get("expected_delivery_date"))),
                                ("Actual Delivery", format_datetime(details.get("actual_delivery_date"))),
                                ("Complaint", details.get("customer_complaint")),
                                ("Notes", details.get("notes")),
                            ],
                            status=details.get("job_status"),
                            columns=3,
                        )
                    else:
                        show_info("Job card details not found.")

                    with st.expander("1. Inspection History", expanded=True):
                        insp_rows = format_records(
                            get_job_inspection_history(jid),
                            datetime_fields=("inspection_date",),
                        )
                        render_table(insp_rows, empty_message="No inspections recorded for this job.")

                    with st.expander("2. Mechanic Assignment History", expanded=True):
                        mech_rows = format_records(
                            get_job_mechanic_history(jid),
                            datetime_fields=("assigned_at", "started_at", "completed_at"),
                            status_fields=("assignment_status",),
                        )
                        render_table(mech_rows, empty_message="No mechanic assignments recorded for this job.")

                    with st.expander("3. Parts Used History", expanded=True):
                        part_rows = format_records(
                            get_job_parts_history(jid),
                            currency_fields=("unit_price", "total_price"),
                            datetime_fields=("used_at",),
                        )
                        render_table(part_rows, empty_message="No spare parts recorded for this job.")

                    with st.expander("4. Billing & Payment History", expanded=True):
                        bill_rows = format_records(
                            get_job_billing_history(jid),
                            currency_fields=(
                                "labour_cost",
                                "parts_cost",
                                "other_charges",
                                "tax_amount",
                                "grand_total",
                                "payment_amount",
                            ),
                            negative_currency_fields=("discount",),
                            date_fields=("invoice_date", "due_date"),
                            datetime_fields=("payment_date",),
                            status_fields=("payment_status", "individual_payment_status"),
                        )
                        render_table(bill_rows, empty_message="No billing records found for this job.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No job cards available.")
