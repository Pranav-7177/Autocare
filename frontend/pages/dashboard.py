"""Dashboard overview page."""

import streamlit as st

from frontend.components.cards import render_kpi_row
from frontend.components.charts import render_bar_chart, render_line_chart
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info
from frontend.utils.helpers import build_chart_counts, build_float_series, format_currency
from services.reports_service import (
    get_dashboard_summary,
    get_job_status_report,
    get_monthly_revenue_report,
    get_popular_services_report,
)


def render() -> None:
    """Render the main AutoCare dashboard summary metrics and interactive charts."""
    render_page_header("Dashboard", breadcrumb="AutoCare / Dashboard")

    try:
        summary = get_dashboard_summary()
        job_status_rows = get_job_status_report()
        job_statuses = {
            row["job_status"]: int(row["total_jobs"])
            for row in job_status_rows
        }
        completed_jobs = job_statuses.get("COMPLETED", 0) + job_statuses.get("CLOSED", 0)
        active_jobs = sum(
            count
            for status, count in job_statuses.items()
            if status not in {"COMPLETED", "CLOSED", "CANCELLED"}
        )

        render_kpi_row([
            ("Customers", summary["total_customers"]),
            ("Vehicles", summary["total_vehicles"]),
            ("Active Jobs", active_jobs),
            ("Completed Jobs", completed_jobs),
        ])
        render_kpi_row([
            ("Mechanics", summary["total_mechanics"]),
            ("Spare Parts", summary["total_parts"]),
            ("Total Revenue", format_currency(summary["total_revenue"])),
            ("Low Stock Parts", summary["low_stock_parts"]),
        ])

        st.divider()
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Job Status Distribution")
            if job_status_rows:
                render_bar_chart(
                    build_chart_counts(job_status_rows, "job_status", "total_jobs"),
                    x_label="Job Status",
                    y_label="Jobs",
                )
            else:
                show_info("No job card data available yet.")

        with col_right:
            st.subheader("Popular Services & Revenue Trend")
            monthly_rows = get_monthly_revenue_report()
            if monthly_rows:
                render_line_chart(
                    build_float_series(monthly_rows, "revenue_month", "total_revenue"),
                    x_label="Month",
                    y_label="Revenue (₹)",
                )
            else:
                popular = get_popular_services_report()
                if popular:
                    render_bar_chart(
                        build_chart_counts(popular, "service_type", "total_jobs"),
                        x_label="Service Type",
                        y_label="Jobs",
                    )
                else:
                    show_info("No service or revenue trend data available yet.")
    except Exception as exc:
        show_error(f"Unable to load dashboard metrics: {exc}")
