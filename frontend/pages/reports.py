"""Reports & Analytics page powered by Pandas, NumPy, and Matplotlib."""

import pandas as pd
import streamlit as st

from frontend.components.cards import render_kpi_row
from frontend.components.charts import (
    render_inventory_stock_chart,
    render_job_status_chart,
    render_monthly_revenue_chart,
    render_parts_consumption_chart,
    render_service_category_chart,
    render_service_performance_chart,
)
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info, show_success
from frontend.components.tables import render_searchable_table, render_table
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
from services.job_service import get_all_job_cards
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
from services.service_history_service import get_job_parts_history


def render() -> None:
    """Render the Reports & Analytics page."""
    render_page_header(
        "Reports & Analytics",
        subtitle="View service centre performance, statistical insights, and business reports.",
        breadcrumb="Navigation / Reports",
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
        "Inventory & Parts",
        "Popular Services",
        "Customers",
        "Monthly Revenue",
    ])

    with tab1:
        st.subheader("Job Status Report")
        try:
            job_report = get_job_status_report()
            df = records_to_dataframe(job_report, status_fields=("job_status",))
            if render_table(df, empty_message="No job records found."):
                render_job_status_chart(job_report)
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

        try:
            invoices = get_all_invoices()
            monthly_rows = get_monthly_revenue_report()
            rev_stats = compute_revenue_stats(monthly_rows, invoices)
            st.divider()
            st.subheader("Invoice & Revenue Statistics (NumPy)")
            render_kpi_row([
                ("Total Billed", format_currency(rev_stats["invoice_total_billed"])),
                ("Avg Invoice", format_currency(rev_stats["invoice_avg_value"])),
                ("Monthly Avg Revenue", format_currency(rev_stats["monthly_avg"])),
                ("Peak Month", format_currency(rev_stats["monthly_peak"])),
            ])
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Mechanic Performance")
        try:
            mechanic_report = get_mechanic_performance_report()
            job_report = get_job_status_report()
            perf = compute_service_performance_stats(mechanic_report, job_report)
            render_kpi_row([
                ("Job Completion Rate", f"{perf['job_completion_rate']:.1f}%"),
                ("Assignment Completion Rate", f"{perf['assignment_completion_rate']:.1f}%"),
                ("Avg Assignments / Mechanic", f"{perf['avg_assignments_per_mechanic']:.1f}"),
                ("Avg Completed / Mechanic", f"{perf['avg_completed_per_mechanic']:.1f}"),
            ])
            df = records_to_dataframe(mechanic_report)
            if render_table(df, empty_message="No mechanic records found."):
                render_service_performance_chart(mechanic_report)
        except Exception as exc:
            show_error(str(exc))

    with tab4:
        st.subheader("Inventory & Parts Consumption Report")
        try:
            inventory_report = get_inventory_report()
            parts_rows = get_all_parts()
            inv_stats = compute_inventory_stats(parts_rows)
            render_kpi_row([
                ("Total SKUs", inv_stats["total_skus"]),
                ("Total Units", inv_stats["total_units"]),
                ("Inventory Value", format_currency(inv_stats["total_value"])),
                ("Avg Unit Price", format_currency(inv_stats["avg_unit_price"])),
            ])

            df_inv = records_to_dataframe(
                inventory_report,
                currency_fields=("unit_price",),
                status_fields=("stock_status",),
            )
            if render_table(df_inv, empty_message="No inventory records found."):
                render_inventory_stock_chart(inventory_report)

                if inventory_report:
                    raw_inv_df = pd.DataFrame([dict(r) for r in inventory_report])
                    raw_inv_df["category"] = raw_inv_df["category"].fillna("Uncategorized")
                    raw_inv_df["stock_value"] = raw_inv_df.apply(
                        lambda r: float(r["unit_price"] or 0) * int(r["stock_quantity"] or 0),
                        axis=1,
                    )
                    cat_summary = (
                        raw_inv_df.groupby("category", as_index=False)
                        .agg(
                            parts_count=("part_id", "count"),
                            total_units=("stock_quantity", "sum"),
                            category_value=("stock_value", "sum"),
                        )
                        .sort_values("category_value", ascending=False)
                    )
                    cat_summary["category_value"] = cat_summary["category_value"].apply(format_currency)
                    cat_summary = cat_summary.rename(
                        columns={
                            "category": "Category",
                            "parts_count": "Parts Count",
                            "total_units": "Total Units",
                            "category_value": "Stock Valuation",
                        }
                    )
                    st.subheader("Category-Wise Inventory Summary (Pandas)")
                    render_table(cat_summary)

                low_stock = [
                    item for item in inventory_report
                    if item["stock_status"] in ["LOW_STOCK", "OUT_OF_STOCK"]
                ]
                st.subheader("Low Stock Items")
                if low_stock:
                    render_table(
                        records_to_dataframe(
                            low_stock,
                            currency_fields=("unit_price",),
                            status_fields=("stock_status",),
                        )
                    )
                else:
                    show_success("All parts have sufficient stock.")

            st.subheader("Parts Consumption Analysis")
            job_cards = get_all_job_cards()
            parts_usage_df = aggregate_parts_consumption(job_cards, get_job_parts_history)
            if not parts_usage_df.empty:
                display_usage = parts_usage_df.copy()
                display_usage["Total Spend"] = display_usage["Total Spend"].apply(format_currency)
                render_table(display_usage)
                render_parts_consumption_chart(parts_usage_df)
            else:
                show_info("No spare parts consumption recorded on job cards yet.")
        except Exception as exc:
            show_error(str(exc))

    with tab5:
        st.subheader("Popular Services")
        try:
            services = get_popular_services_report()
            df = records_to_dataframe(services)
            if render_table(df, empty_message="No service records found."):
                render_service_category_chart(services)
        except Exception as exc:
            show_error(str(exc))

    with tab6:
        st.subheader("Customer Report")
        try:
            customers = get_customer_report()
            df = records_to_dataframe(
                customers,
                currency_fields=("total_spending", "total_spent", "total_revenue"),
                datetime_fields=("last_visit", "last_service_date"),
            )
            render_searchable_table(
                df,
                search_label="Search Customer Report",
                search_key="customer_report_search",
                empty_message="No customer records found.",
                sort_options=["Full Name", "Total Vehicles", "Total Jobs", "Total Spending"],
            )
        except Exception as exc:
            show_error(str(exc))

    with tab7:
        st.subheader("Monthly Revenue Analysis")
        try:
            monthly_report = get_monthly_revenue_report()
            df = records_to_dataframe(
                monthly_report,
                currency_fields=("total_revenue",),
            )
            if render_table(df, empty_message="No monthly revenue records found."):
                render_monthly_revenue_chart(monthly_report)
        except Exception as exc:
            show_error(str(exc))
