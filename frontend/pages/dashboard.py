"""Dashboard overview page with modern KPI cards, NumPy statistics, Pandas summaries, and Matplotlib charts."""

import streamlit as st

from frontend.components.cards import render_kpi_row, render_modern_kpi_grid
from frontend.components.charts import (
    render_inventory_stock_chart,
    render_job_status_chart,
    render_monthly_revenue_chart,
    render_parts_consumption_chart,
    render_service_category_chart,
    render_service_performance_chart,
)
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error
from frontend.components.tables import render_table
from frontend.utils.helpers import (
    aggregate_parts_consumption,
    compute_inventory_stats,
    compute_revenue_stats,
    compute_service_performance_stats,
    format_currency,
    records_to_dataframe,
)
from services.billing_service import get_all_invoices
from services.inventory_service import get_all_parts
from services.job_service import VALID_JOB_STATUSES, get_all_job_cards
from services.reports_service import (
    get_dashboard_summary,
    get_inventory_report,
    get_job_status_report,
    get_mechanic_performance_report,
    get_monthly_revenue_report,
    get_popular_services_report,
)
from services.service_history_service import get_job_parts_history


def render() -> None:
    """Render the main AutoCare dashboard with modern KPI cards, filters, stats, and Matplotlib charts."""
    render_page_header(
        "Dashboard",
        subtitle="Real-time workshop metrics, analytics, and operational insights",
        breadcrumb="Navigation / Dashboard",
    )

    try:
        summary = get_dashboard_summary()
        job_status_rows = get_job_status_report()
        monthly_rows = get_monthly_revenue_report()
        popular_services = get_popular_services_report()
        inventory_rows = get_inventory_report()
        mechanic_rows = get_mechanic_performance_report()
        parts_rows = get_all_parts()
        invoices = get_all_invoices()
        job_cards = get_all_job_cards()

        job_statuses = {row["job_status"]: int(row["total_jobs"]) for row in job_status_rows}
        completed_jobs = job_statuses.get("COMPLETED", 0) + job_statuses.get("CLOSED", 0)
        active_jobs = sum(
            count
            for status, count in job_statuses.items()
            if status not in {"COMPLETED", "CLOSED", "CANCELLED"}
        )

        low_stock_count = int(summary["low_stock_parts"] or 0)
        cards = [
            {
                "key": "customers",
                "label": "Total Customers",
                "value": f"{summary['total_customers']:,}",
                "subtitle": "Registered vehicle owners",
                "icon": "👥",
                "accent": "blue",
                "nav_target": "autocare_customers",
                "nav_label": "View Customers",
            },
            {
                "key": "vehicles",
                "label": "Total Vehicles",
                "value": f"{summary['total_vehicles']:,}",
                "subtitle": "Serviced fleet records",
                "icon": "🚗",
                "accent": "cyan",
                "nav_target": "autocare_vehicles",
                "nav_label": "View Vehicles",
            },
            {
                "key": "mechanics",
                "label": "Total Mechanics",
                "value": f"{summary['total_mechanics']:,}",
                "subtitle": "Workshop technicians",
                "icon": "🔧",
                "accent": "purple",
                "nav_target": "autocare_mechanics",
                "nav_label": "View Mechanics",
            },
            {
                "key": "active_jobs",
                "label": "Active Jobs",
                "value": f"{active_jobs:,}",
                "subtitle": f"{completed_jobs:,} completed / closed",
                "icon": "🛠️",
                "accent": "orange",
                "nav_target": "autocare_job_cards",
                "nav_label": "View Job Cards",
            },
            {
                "key": "parts",
                "label": "Total Spare Parts",
                "value": f"{summary['total_parts']:,}",
                "subtitle": "Active inventory SKUs",
                "icon": "📦",
                "accent": "cyan",
                "nav_target": "autocare_inventory",
                "nav_label": "View Inventory",
            },
            {
                "key": "invoices",
                "label": "Total Invoices",
                "value": f"{summary['total_invoices']:,}",
                "subtitle": "Generated customer bills",
                "icon": "🧾",
                "accent": "blue",
                "nav_target": "autocare_invoices",
                "nav_label": "View Billing",
            },
            {
                "key": "revenue",
                "label": "Total Revenue",
                "value": format_currency(summary["total_revenue"]),
                "subtitle": "Collected payments",
                "icon": "💰",
                "accent": "emerald",
                "nav_target": "autocare_reports",
                "nav_label": "Open Reports",
            },
            {
                "key": "low_stock",
                "label": "Low Stock Alerts",
                "value": f"{low_stock_count:,}",
                "subtitle": "Parts at or below threshold",
                "icon": "⚠️",
                "accent": "coral" if low_stock_count > 0 else "emerald",
                "nav_target": "autocare_inventory",
                "nav_label": "Restock Alerts",
            },
        ]
        render_modern_kpi_grid(cards, columns_per_row=4)

        st.divider()
        st.subheader("Statistical Highlights (NumPy Analytics)")
        rev_stats = compute_revenue_stats(monthly_rows, invoices)
        inv_stats = compute_inventory_stats(parts_rows)
        perf_stats = compute_service_performance_stats(mechanic_rows, job_status_rows)

        render_kpi_row([
            ("Inventory Valuation", format_currency(inv_stats["total_value"])),
            ("Avg Invoice Value", format_currency(rev_stats["invoice_avg_value"])),
            ("Job Completion Rate", f"{perf_stats['job_completion_rate']:.1f}%"),
            ("Avg Assignments / Mechanic", f"{perf_stats['avg_assignments_per_mechanic']:.1f}"),
        ])

        st.divider()
        st.subheader("Interactive Analytics & Filters")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            selected_statuses = st.multiselect(
                "Filter Job Status Chart",
                options=sorted(VALID_JOB_STATUSES),
                default=[],
                key="dash_status_filter",
                placeholder="All statuses",
            )
        with col_f2:
            stock_focus = st.selectbox(
                "Inventory Chart Scope",
                ["All Parts", "Low & Out of Stock Only"],
                key="dash_inventory_filter",
            )

        filtered_status_rows = (
            [r for r in job_status_rows if r["job_status"] in selected_statuses]
            if selected_statuses
            else job_status_rows
        )
        filtered_inventory_rows = (
            [r for r in inventory_rows if r["stock_status"] in {"LOW_STOCK", "OUT_OF_STOCK"}]
            if stock_focus == "Low & Out of Stock Only"
            else inventory_rows
        )

        c1, c2 = st.columns(2)
        with c1:
            render_job_status_chart(filtered_status_rows)
        with c2:
            render_monthly_revenue_chart(monthly_rows)

        c3, c4 = st.columns(2)
        with c3:
            render_service_category_chart(popular_services)
        with c4:
            render_inventory_stock_chart(filtered_inventory_rows)

        c5, c6 = st.columns(2)
        with c5:
            render_service_performance_chart(mechanic_rows)
        with c6:
            parts_usage_df = aggregate_parts_consumption(job_cards, get_job_parts_history)
            render_parts_consumption_chart(parts_usage_df)

        if job_cards:
            with st.expander("Recent Job Cards Snapshot"):
                recent_df = records_to_dataframe(
                    job_cards[:5],
                    columns=(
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
                    ),
                    labels={
                        "job_id": "Job ID",
                        "job_number": "Job Number",
                        "job_status": "Status",
                        "check_in_date": "Check-In",
                    },
                    datetime_fields=("check_in_date",),
                    date_fields=("expected_delivery_date",),
                    status_fields=("job_status",),
                    exclude_fields=("created_by", "actual_delivery_date", "notes", "created_at", "updated_at"),
                )
                render_table(recent_df)
    except Exception as exc:
        show_error(f"Unable to load dashboard metrics: {exc}")
