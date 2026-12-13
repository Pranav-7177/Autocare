"""Reports & Analytics page."""

import streamlit as st

from frontend.components.cards import render_kpi_row
from frontend.components.charts import render_bar_chart, render_line_chart
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info, show_success
from frontend.components.tables import render_table
from frontend.utils.helpers import build_chart_counts, build_float_series, format_currency, format_records
from services.reports_service import (
    get_customer_report,
    get_dashboard_summary,
    get_inventory_report,
    get_job_status_report,
    get_mechanic_performance_report,
    get_monthly_revenue_report,
    get_popular_services_report,
    get_revenue_report,
)


def render() -> None:
    """Render the Reports & Analytics page."""
    render_page_header(
        "📊 Reports & Analytics",
        subtitle="View service centre performance and business reports",
        breadcrumb="AutoCare / Reports",
    )

    st.subheader("Dashboard Overview")
    try:
        summary = get_dashboard_summary()
        render_kpi_row([
            ("Customers", summary["total_customers"]),
            ("Vehicles", summary["total_vehicles"]),
            ("Mechanics", summary["total_mechanics"]),
            ("Total Jobs", summary["total_jobs"]),
        ])
        render_kpi_row([
            ("Spare Parts", summary["total_parts"]),
            ("Invoices", summary["total_invoices"]),
            ("Revenue", format_currency(summary["total_revenue"])),
            ("Low Stock Parts", summary["low_stock_parts"]),
        ])
    except Exception as exc:
        show_error(f"Dashboard error: {exc}")

    st.divider()

    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Job Status",
        "Revenue",
        "Mechanic Performance",
        "Inventory",
        "Popular Services",
        "Customers",
        "Monthly Revenue",
    ])

    with tab1:
        st.subheader("Job Status Report")
        try:
            job_report = get_job_status_report()
            formatted = format_records(job_report, status_fields=("job_status",))
            if render_table(formatted, empty_message="No job records found."):
                render_bar_chart(
                    build_chart_counts(job_report, "job_status", "total_jobs"),
                    x_label="Job Status",
                    y_label="Total Jobs",
                )
        except Exception as exc:
            show_error(str(exc))

    with tab2:
        st.subheader("Revenue Report")
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date", key="revenue_start_date")
        with col2:
            end_date = st.date_input("End Date", key="revenue_end_date")

        if st.button("Generate Revenue Report"):
            try:
                revenue = get_revenue_report(start_date, end_date)
                if revenue:
                    render_kpi_row([
                        ("Total Revenue", format_currency(revenue["total_revenue"])),
                        ("Transactions", revenue["total_transactions"]),
                        ("Invoices Paid", revenue["invoices_paid"]),
                    ])
                else:
                    show_info("No revenue records found.")
            except Exception as exc:
                show_error(str(exc))

    with tab3:
        st.subheader("Mechanic Performance")
        try:
            mechanic_report = get_mechanic_performance_report()
            formatted = format_records(mechanic_report)
            if render_table(formatted, empty_message="No mechanic records found."):
                chart_data = {
                    str(row["mechanic_name"] or f"Mechanic {row['mechanic_id']}"): int(row["completed_jobs"] or 0)
                    for row in mechanic_report
                }
                render_bar_chart(chart_data, x_label="Mechanic", y_label="Completed Jobs")
        except Exception as exc:
            show_error(str(exc))

    with tab4:
        st.subheader("Inventory Report")
        try:
            inventory_report = get_inventory_report()
            formatted_inv = format_records(
                inventory_report,
                currency_fields=("unit_price",),
                status_fields=("stock_status",),
            )
            if render_table(formatted_inv, empty_message="No inventory records found."):
                low_stock = [
                    item for item in inventory_report
                    if item["stock_status"] in ["LOW_STOCK", "OUT_OF_STOCK"]
                ]
                st.subheader("Low Stock Items")
                if low_stock:
                    render_table(
                        format_records(
                            low_stock,
                            currency_fields=("unit_price",),
                            status_fields=("stock_status",),
                        )
                    )
                else:
                    show_success("All parts have sufficient stock.")
        except Exception as exc:
            show_error(str(exc))

    with tab5:
        st.subheader("Popular Services")
        try:
            services = get_popular_services_report()
            formatted = format_records(services)
            if render_table(formatted, empty_message="No service records found."):
                render_bar_chart(
                    build_chart_counts(services, "service_type", "total_jobs"),
                    x_label="Service Type",
                    y_label="Total Jobs",
                )
        except Exception as exc:
            show_error(str(exc))

    with tab6:
        st.subheader("Customer Report")
        try:
            customers = get_customer_report()
            formatted = format_records(
                customers,
                currency_fields=("total_spent", "total_revenue"),
                datetime_fields=("last_visit", "last_service_date"),
            )
            render_table(formatted, empty_message="No customer records found.")
        except Exception as exc:
            show_error(str(exc))

    with tab7:
        st.subheader("Monthly Revenue Analysis")
        try:
            monthly_report = get_monthly_revenue_report()
            formatted = format_records(
                monthly_report,
                currency_fields=("total_revenue",),
            )
            if render_table(formatted, empty_message="No monthly revenue records found."):
                render_line_chart(
                    build_float_series(monthly_report, "revenue_month", "total_revenue"),
                    x_label="Month",
                    y_label="Revenue (₹)",
                )
        except Exception as exc:
            show_error(str(exc))
