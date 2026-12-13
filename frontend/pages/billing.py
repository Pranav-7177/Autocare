"""Billing & Payments (Invoice Management) page with dedicated Payments tab and cost prefill."""

from decimal import Decimal
from html import escape
import streamlit as st

from frontend.components.cards import render_detail_card, render_kpi_row
from frontend.components.navbar import render_page_header
from frontend.components.notifications import (
    render_status_badge,
    show_error,
    show_info,
    show_success,
    status_badge_html,
)
from frontend.components.tables import render_searchable_table, render_table
from frontend.config import PAYMENT_METHODS, PAYMENT_STATUSES
from frontend.utils.helpers import (
    compute_numeric_stats,
    format_currency,
    format_date,
    format_null,
    generate_invoice_pdf,
    records_to_dataframe,
)
from frontend.utils.session import get_current_user, invalidate_dashboard_cache
from services.billing_service import (
    create_invoice,
    delete_invoice,
    get_all_invoices,
    get_all_payments,
    get_invoice_by_id,
    get_invoice_by_job,
    get_payments_by_invoice,
    record_payment,
    update_invoice,
    update_payment_status,
)
from services.estimate_service import get_estimates_by_job
from services.inventory_service import get_parts_used_by_job
from services.service_history_service import get_job_service_details


def _invoices_df(rows):
    return records_to_dataframe(
        rows,
        labels={
            "invoice_id": "Invoice ID",
            "job_id": "Job ID",
            "payment_status": "Payment Status",
        },
        currency_fields=("labour_cost", "parts_cost", "other_charges", "tax_amount", "grand_total"),
        negative_currency_fields=("discount",),
        date_fields=("invoice_date", "due_date"),
        status_fields=("payment_status",),
    )


def _payments_df(rows):
    return records_to_dataframe(
        rows,
        labels={
            "payment_id": "Payment ID",
            "invoice_id": "Invoice ID",
            "received_by": "Received By",
            "payment_status": "Payment Status",
        },
        currency_fields=("amount",),
        datetime_fields=("payment_date",),
        status_fields=("payment_status",),
    )


def _printable_invoice_html(invoice, job_details=None) -> str:
    """Build clean self-contained HTML for printing an invoice."""
    inv_no = escape(str(format_null(invoice.get("invoice_number"))))
    status = escape(str(format_null(invoice.get("payment_status"))))
    vehicle_line = ""
    if job_details:
        vehicle_line = (
            f"<p><strong>Customer:</strong> {escape(str(format_null(job_details.get('customer_name'))))} "
            f"({escape(str(format_null(job_details.get('customer_phone'))))})<br/>"
            f"<strong>Vehicle:</strong> {escape(str(format_null(job_details.get('registration_number'))))} "
            f"— {escape(str(format_null(job_details.get('make'))))} {escape(str(format_null(job_details.get('model'))))}</p>"
        )

    return f"""
    <div style="font-family: Arial, sans-serif; color: #0f172a; background: #ffffff; padding: 24px; border-radius: 8px; border: 1px solid #cbd5e1;">
      <div style="display:flex; justify-content:space-between; align-items:center; border-bottom: 2px solid #1e293b; padding-bottom: 12px;">
        <div>
          <h2 style="margin:0;">AutoCare Vehicle Service Centre</h2>
          <small style="color:#475569;">Official Tax Invoice</small>
        </div>
        <button onclick="window.print()" style="padding:8px 14px; background:#2563eb; color:#fff; border:none; border-radius:6px; cursor:pointer;">Print Invoice</button>
      </div>
      <div style="margin-top:16px;">
        <p>
          <strong>Invoice Number:</strong> {inv_no}<br/>
          <strong>Invoice ID:</strong> {escape(str(invoice.get("invoice_id")))}<br/>
          <strong>Job ID:</strong> {escape(str(invoice.get("job_id")))}<br/>
          <strong>Invoice Date:</strong> {escape(format_date(invoice.get("invoice_date")))}<br/>
          <strong>Due Date:</strong> {escape(format_date(invoice.get("due_date")))}<br/>
          <strong>Payment Status:</strong> {status}
        </p>
        {vehicle_line}
      </div>
      <table style="width:100%; border-collapse:collapse; margin-top:14px;">
        <thead>
          <tr style="background:#f1f5f9;">
            <th style="text-align:left; padding:8px; border:1px solid #cbd5e1;">Cost Breakdown</th>
            <th style="text-align:right; padding:8px; border:1px solid #cbd5e1;">Amount</th>
          </tr>
        </thead>
        <tbody>
          <tr><td style="padding:8px; border:1px solid #e2e8f0;">Labour</td><td style="text-align:right; padding:8px; border:1px solid #e2e8f0;">{escape(format_currency(invoice.get("labour_cost")))}</td></tr>
          <tr><td style="padding:8px; border:1px solid #e2e8f0;">Parts</td><td style="text-align:right; padding:8px; border:1px solid #e2e8f0;">{escape(format_currency(invoice.get("parts_cost")))}</td></tr>
          <tr><td style="padding:8px; border:1px solid #e2e8f0;">Other Charges</td><td style="text-align:right; padding:8px; border:1px solid #e2e8f0;">{escape(format_currency(invoice.get("other_charges")))}</td></tr>
          <tr><td style="padding:8px; border:1px solid #e2e8f0;">Tax</td><td style="text-align:right; padding:8px; border:1px solid #e2e8f0;">{escape(format_currency(invoice.get("tax_amount")))}</td></tr>
          <tr><td style="padding:8px; border:1px solid #e2e8f0;">Discount</td><td style="text-align:right; padding:8px; border:1px solid #e2e8f0;">{escape(format_currency(invoice.get("discount"), show_negative=True))}</td></tr>
          <tr style="background:#eff6ff; font-weight:bold;">
            <td style="padding:10px; border:1px solid #93c5fd;">Grand Total</td>
            <td style="text-align:right; padding:10px; border:1px solid #93c5fd;">{escape(format_currency(invoice.get("grand_total")))}</td>
          </tr>
        </tbody>
      </table>
      <p style="margin-top:12px;"><strong>Notes:</strong> {escape(str(format_null(invoice.get("notes"))))}</p>
    </div>
    """


def render_invoice_details(invoice: dict, *, key_prefix: str = "inv") -> None:
    """Render a professional itemized invoice card, payment status badge, print view, and PDF export."""
    job_details = None
    try:
        job_details = get_job_service_details(int(invoice["job_id"]))
    except Exception:
        job_details = None

    with st.container(border=True):
        col_title, col_badge = st.columns([3, 1])
        with col_title:
            st.markdown(f"### Invoice Number: `{format_null(invoice.get('invoice_number'))}`")
        with col_badge:
            st.markdown(
                f"<div style='text-align:right; padding-top:0.4rem;'>Payment Status: "
                f"{status_badge_html(invoice.get('payment_status'))}</div>",
                unsafe_allow_html=True,
            )

        meta_fields = [
            ("Invoice Number", invoice.get("invoice_number")),
            ("Invoice ID", invoice.get("invoice_id")),
            ("Job ID", invoice.get("job_id")),
            ("Invoice Date", format_date(invoice.get("invoice_date"))),
            ("Due Date", format_date(invoice.get("due_date"))),
            ("Notes", invoice.get("notes")),
        ]
        if job_details:
            meta_fields.extend([
                ("Customer", job_details.get("customer_name")),
                ("Vehicle", f"{format_null(job_details.get('registration_number'))} ({format_null(job_details.get('make'))} {format_null(job_details.get('model'))})"),
            ])

        render_detail_card("Invoice Metadata", meta_fields, columns=3)

        st.markdown("**Cost Breakdown**")
        breakdown = [
            {"Item": "Labour", "Amount": format_currency(invoice.get("labour_cost"))},
            {"Item": "Parts", "Amount": format_currency(invoice.get("parts_cost"))},
            {"Item": "Other Charges", "Amount": format_currency(invoice.get("other_charges"))},
            {"Item": "Tax", "Amount": format_currency(invoice.get("tax_amount"))},
            {"Item": "Discount", "Amount": format_currency(invoice.get("discount"), show_negative=True)},
            {"Item": "Grand Total", "Amount": format_currency(invoice.get("grand_total"))},
        ]
        render_table(breakdown)

        col_pdf, col_print = st.columns([1, 1])
        with col_pdf:
            pdf_bytes = generate_invoice_pdf(invoice, job_details=job_details)
            st.download_button(
                "📄 Download Invoice PDF",
                data=pdf_bytes,
                file_name=f"{invoice.get('invoice_number', 'invoice')}.pdf",
                mime="application/pdf",
                key=f"{key_prefix}_pdf_{invoice.get('invoice_id')}",
                width="stretch",
            )
        with col_print:
            if st.button(
                "🖨️ Open Print Preview",
                key=f"{key_prefix}_print_btn_{invoice.get('invoice_id')}",
                width="stretch",
            ):
                st.session_state[f"{key_prefix}_show_print_{invoice.get('invoice_id')}"] = True

        if st.session_state.get(f"{key_prefix}_show_print_{invoice.get('invoice_id')}"):
            st.iframe(_printable_invoice_html(invoice, job_details=job_details), height=560)


def render() -> None:
    """Render the Invoice & Billing Management page."""
    render_page_header(
        "Billing & Invoices",
        subtitle="Manage customer invoices, payments, printing, and PDF exports.",
        breadcrumb="Navigation / Billing & Invoices",
    )
    current_user = get_current_user()
    default_user_id = int(current_user["user_id"]) if current_user else 1

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Create Invoice",
        "View Invoices",
        "💳 Payments",
        "Update Invoice",
        "Delete Invoice",
    ])

    with tab1:
        st.subheader("Create New Invoice")
        job_id = st.number_input("Job ID", min_value=1, step=1, key="create_inv_job_id")

        prefill_labour = 0.0
        prefill_parts = 0.0
        prefill_other = 0.0
        prefill_tax = 0.0
        try:
            job_estimates = get_estimates_by_job(int(job_id))
            approved_est = next((e for e in job_estimates if e["estimate_status"] == "APPROVED"), None)
            chosen_est = approved_est or (job_estimates[0] if job_estimates else None)
            used_parts = get_parts_used_by_job(int(job_id))
            parts_used_sum = sum((Decimal(str(p["total_price"] or 0)) for p in used_parts), Decimal("0.00"))
            if chosen_est:
                prefill_labour = float(chosen_est["labour_cost"] or 0)
                prefill_parts = float(parts_used_sum if parts_used_sum > 0 else (chosen_est["parts_cost"] or 0))
                prefill_other = float(chosen_est["other_charges"] or 0)
                prefill_tax = float(chosen_est["tax_amount"] or 0)
                show_info(
                    f"Loaded reference costs from estimate {chosen_est['estimate_number']} ({chosen_est['estimate_status']})"
                    + (f" and {len(used_parts)} recorded spare part item(s)." if used_parts else ".")
                )
            elif used_parts:
                prefill_parts = float(parts_used_sum)
                show_info(f"Loaded parts cost ({format_currency(parts_used_sum)}) from {len(used_parts)} recorded spare part(s).")
        except Exception:
            pass

        with st.form("create_invoice_form"):
            labour_cost = st.number_input("Labour Cost", min_value=0.0, value=prefill_labour)
            parts_cost = st.number_input("Parts Cost", min_value=0.0, value=prefill_parts)
            other_charges = st.number_input("Other Charges", min_value=0.0, value=prefill_other)
            tax_amount = st.number_input("Tax Amount", min_value=0.0, value=prefill_tax)
            discount = st.number_input("Discount", min_value=0.0)
            due_date = st.date_input("Due Date")
            notes = st.text_area("Notes")

            submitted = st.form_submit_button("Create Invoice")
            if submitted:
                try:
                    invoice_id = create_invoice(
                        job_id=int(job_id),
                        labour_cost=labour_cost,
                        parts_cost=parts_cost,
                        other_charges=other_charges,
                        tax_amount=tax_amount,
                        discount=discount,
                        due_date=due_date,
                        notes=notes or None,
                    )
                    show_success(f"Invoice created successfully! ID: {invoice_id}")
                    invalidate_dashboard_cache()
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Invoices")
        invoices = get_all_invoices()

        if invoices:
            inv_stats = compute_numeric_stats([i["grand_total"] for i in invoices])
            unpaid_cnt = sum(1 for i in invoices if i["payment_status"] == "UNPAID")
            render_kpi_row([
                ("Total Invoices", inv_stats["count"]),
                ("Total Billed", format_currency(inv_stats["total"])),
                ("Avg Invoice", format_currency(inv_stats["mean"])),
                ("Unpaid Invoices", unpaid_cnt),
            ])

            render_searchable_table(
                _invoices_df(invoices),
                search_label="Search Invoices (Invoice Number, Job ID, Status)",
                search_key="invoices_table_search",
                sort_options=["Invoice ID", "Job ID", "Payment Status"],
            )

            with st.expander("Detailed Invoice View & Export", expanded=True):
                invoice_map = {i["invoice_id"]: i for i in invoices}
                inspect_id = st.selectbox(
                    "Select Invoice to View",
                    list(invoice_map.keys()),
                    format_func=lambda iid: f"{invoice_map[iid]['invoice_number']} (ID: {iid})",
                    key="inspect_invoice_select",
                )
                selected_record = get_invoice_by_id(inspect_id)
                if selected_record:
                    render_invoice_details(selected_record, key_prefix="view_inv")

            st.subheader("Search Invoice by Job ID")
            search_job = st.number_input(
                "Enter Job ID",
                min_value=1,
                step=1,
                key="invoice_search_job",
            )
            if st.button("Search Invoice"):
                try:
                    record = get_invoice_by_job(int(search_job))
                    if record:
                        render_invoice_details(record, key_prefix="search_inv")
                    else:
                        show_info("No invoice found.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No invoices found.")

    with tab3:
        st.subheader("Payments Management")
        invoices = get_all_invoices()
        payments = get_all_payments()

        if payments:
            pay_stats = compute_numeric_stats(
                [p["amount"] for p in payments if p["payment_status"] == "SUCCESS"]
            )
            render_kpi_row([
                ("Total Payments", len(payments)),
                ("Successful Payments", pay_stats["count"]),
                ("Total Collected", format_currency(pay_stats["total"])),
                ("Avg Payment", format_currency(pay_stats["mean"])),
            ])

        if invoices:
            invoice_map = {i["invoice_id"]: i for i in invoices}
            selected_invoice = st.selectbox(
                "Select Invoice",
                list(invoice_map.keys()),
                format_func=lambda iid: f"{invoice_map[iid]['invoice_number']} (ID: {iid})",
                key="pay_tab_invoice_select",
            )
            st.caption(f"Invoice Grand Total: {format_currency(invoice_map[selected_invoice]['grand_total'])}")
            render_status_badge(invoice_map[selected_invoice]["payment_status"], label="Invoice Payment Status")

            with st.form("record_payment_form"):
                amount = st.number_input(
                    "Payment Amount",
                    min_value=0.01,
                    value=max(float(invoice_map[selected_invoice]["grand_total"] or 0), 0.01),
                    key="pay_tab_amount",
                )
                payment_method = st.selectbox("Payment Method", PAYMENT_METHODS, key="pay_tab_method")
                transaction_reference = st.text_input("Transaction Reference", key="pay_tab_ref")
                received_by = st.number_input(
                    "Received By (User ID)",
                    min_value=1,
                    step=1,
                    value=default_user_id,
                    key="pay_tab_received_by",
                )
                remarks = st.text_area("Payment Remarks", key="pay_tab_remarks")
                pay_submit = st.form_submit_button("Record Payment")

                if pay_submit:
                    try:
                        payment_id = record_payment(
                            invoice_id=selected_invoice,
                            amount=amount,
                            payment_method=payment_method,
                            transaction_reference=transaction_reference or None,
                            received_by=int(received_by),
                            remarks=remarks or None,
                        )
                        show_success(f"Payment recorded! ID: {payment_id}")
                        invalidate_dashboard_cache()
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))

            st.divider()
            st.subheader("Payment Records")
            col_all, col_sel = st.columns(2)
            with col_all:
                if st.button("View All Payments", width="stretch"):
                    st.session_state["payments_view_mode"] = "all"
            with col_sel:
                if st.button("View Payments for Selected Invoice", width="stretch"):
                    st.session_state["payments_view_mode"] = "invoice"

            view_mode = st.session_state.get("payments_view_mode", "all")
            if view_mode == "invoice":
                render_table(
                    _payments_df(get_payments_by_invoice(selected_invoice)),
                    empty_message="No payments found for selected invoice.",
                )
            else:
                render_searchable_table(
                    _payments_df(payments),
                    search_label="Search Payments (Invoice ID, Method, Reference, Status)",
                    search_key="payments_table_search",
                    empty_message="No payments found.",
                    sort_options=["Payment ID", "Invoice ID", "Payment Status"],
                )

            if payments:
                st.divider()
                st.subheader("Update Payment Status")
                payment_ids = [p["payment_id"] for p in payments]
                selected_payment = st.selectbox("Select Payment ID", payment_ids, key="pay_tab_status_id")
                current_pay = next((p for p in payments if p["payment_id"] == selected_payment), None)
                if current_pay:
                    render_status_badge(current_pay["payment_status"], label="Current Payment Status")
                new_status = st.selectbox("New Payment Status", PAYMENT_STATUSES, key="pay_tab_new_status")

                if st.button("Update Payment Status"):
                    try:
                        result = update_payment_status(selected_payment, new_status)
                        invalidate_dashboard_cache()
                        show_success(f"Payment status updated! Invoice status: {result}")
                        st.rerun()
                    except Exception as exc:
                        show_error(str(exc))
        else:
            show_info("Create an invoice before recording payments.")

    with tab4:
        st.subheader("Update Invoice")
        invoices = get_all_invoices()
        if invoices:
            invoice_ids = [i["invoice_id"] for i in invoices]
            selected_id = st.selectbox("Select Invoice ID", invoice_ids, key="update_invoice_id")
            record = get_invoice_by_id(selected_id)

            if record:
                with st.form("update_invoice_form"):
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
                    discount = st.number_input(
                        "Discount", min_value=0.0, value=float(record["discount"])
                    )
                    due_date = st.date_input("Due Date", value=record["due_date"])
                    notes = st.text_area("Notes", value=record["notes"] or "")

                    submitted = st.form_submit_button("Update Invoice")
                    if submitted:
                        try:
                            update_invoice(
                                invoice_id=selected_id,
                                labour_cost=labour_cost,
                                parts_cost=parts_cost,
                                other_charges=other_charges,
                                tax_amount=tax_amount,
                                discount=discount,
                                due_date=due_date,
                                notes=notes or None,
                            )
                            show_success("Invoice updated successfully!")
                            invalidate_dashboard_cache()
                            st.rerun()
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No invoices available.")

    with tab5:
        st.subheader("Delete Invoice")
        invoices = get_all_invoices()
        if invoices:
            invoice_ids = [i["invoice_id"] for i in invoices]
            delete_id = st.selectbox("Select Invoice ID", invoice_ids, key="delete_invoice_id")
            confirm = st.checkbox("Confirm invoice deletion")

            if st.button("Delete Invoice", disabled=not confirm):
                try:
                    result = delete_invoice(delete_id)
                    if result:
                        invalidate_dashboard_cache()
                        show_success("Invoice deleted successfully!")
                        st.rerun()
                    else:
                        show_error("Invoice not found.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No invoices available.")
