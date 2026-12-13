"""Inventory Management page."""

import streamlit as st

from frontend.components.navbar import render_page_header
from frontend.components.notifications import render_status_badge, show_error, show_info, show_success
from frontend.components.tables import render_searchable_table, render_table
from frontend.config import STOCK_MOVEMENT_TYPES
from frontend.utils.helpers import format_records
from frontend.utils.session import get_current_user
from services.inventory_service import (
    add_part,
    delete_part,
    get_all_parts,
    get_low_stock_parts,
    get_part_by_id,
    update_part,
    update_stock_quantity,
)


def _compute_stock_status(part) -> str:
    qty = part["stock_quantity"] or 0
    min_qty = part["minimum_stock"] or 0
    if qty <= 0:
        return "OUT_OF_STOCK"
    if qty <= min_qty:
        return "LOW_STOCK"
    return "IN_STOCK"


def _format_parts(rows):
    enriched = [
        {**dict(p), "stock_status": _compute_stock_status(p)}
        for p in rows
    ]
    return format_records(
        enriched,
        columns=(
            "part_id",
            "part_code",
            "part_name",
            "category",
            "unit_price",
            "stock_quantity",
            "minimum_stock",
            "stock_status",
            "supplier_name",
            "description",
            "updated_at",
        ),
        labels={
            "part_id": "Part ID",
            "stock_quantity": "In Stock",
            "minimum_stock": "Min Stock",
            "stock_status": "Stock Status",
        },
        currency_fields=("unit_price",),
        datetime_fields=("updated_at",),
        status_fields=("stock_status",),
    )


def render() -> None:
    """Render the Inventory Management page."""
    render_page_header(
        "📦 Inventory Management",
        subtitle="Manage spare parts and stock records",
        breadcrumb="AutoCare / Inventory",
    )
    current_user = get_current_user()

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Part",
        "View Inventory",
        "Update Part",
        "Delete Part",
    ])

    with tab1:
        st.subheader("Add New Spare Part")
        with st.form("add_part_form"):
            part_name = st.text_input("Part Name")
            part_code = st.text_input("Part Code")
            unit_price = st.number_input("Unit Price", min_value=0.0)
            category = st.text_input("Category")
            description = st.text_area("Description")
            stock_quantity = st.number_input("Initial Stock Quantity", min_value=0, step=1)
            minimum_stock = st.number_input("Minimum Stock Level", min_value=0, step=1)
            supplier_name = st.text_input("Supplier Name")

            submitted = st.form_submit_button("Add Part")
            if submitted:
                try:
                    part_id = add_part(
                        part_name=part_name,
                        part_code=part_code,
                        unit_price=unit_price,
                        category=category or None,
                        description=description or None,
                        stock_quantity=int(stock_quantity),
                        minimum_stock=int(minimum_stock),
                        supplier_name=supplier_name or None,
                    )
                    show_success(f"Part added successfully! ID: {part_id}")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Spare Parts")
        parts = get_all_parts()
        formatted_parts = _format_parts(parts)

        if render_searchable_table(
            formatted_parts,
            search_label="Search Spare Parts (Code, Name, Category, Supplier)",
            search_key="inventory_table_search",
            empty_message="No spare parts found.",
        ) or parts:
            st.subheader("Low Stock Parts")
            low_stock = get_low_stock_parts()
            if low_stock:
                render_table(_format_parts(low_stock))
                for item in low_stock:
                    render_status_badge(
                        _compute_stock_status(item),
                        label=f"{item['part_name']} ({item['part_code']}) — Qty: {item['stock_quantity']}",
                    )
            else:
                show_success("No low stock items.")

            st.divider()
            st.subheader("Update Stock Quantity")

            part_ids = [p["part_id"] for p in parts]
            selected_part = st.selectbox("Select Part ID", part_ids, key="stock_part_id")
            movement_type = st.selectbox("Movement Type", STOCK_MOVEMENT_TYPES)
            quantity = st.number_input("Quantity", min_value=1, step=1, key="stock_quantity")
            remarks = st.text_area("Stock Remarks", key="stock_remarks")

            if current_user:
                st.text_input(
                    "Performed By",
                    value=f"{current_user['full_name']} (@{current_user['username']})",
                    disabled=True,
                    key="stock_performed_by_display",
                )

            if st.button("Update Stock"):
                try:
                    new_stock = update_stock_quantity(
                        part_id=selected_part,
                        movement_type=movement_type,
                        quantity=int(quantity),
                        remarks=remarks or None,
                        performed_by=current_user["user_id"] if current_user else None,
                    )
                    show_success(f"Stock updated! Current Quantity: {new_stock}")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab3:
        st.subheader("Update Spare Part")
        parts = get_all_parts()
        if parts:
            part_ids = [p["part_id"] for p in parts]
            selected_id = st.selectbox("Select Part ID", part_ids, key="update_part_id")
            record = get_part_by_id(selected_id)

            if record:
                with st.form("update_part_form"):
                    part_name = st.text_input("Part Name", value=record["part_name"])
                    part_code = st.text_input("Part Code", value=record["part_code"])
                    unit_price = st.number_input(
                        "Unit Price", min_value=0.0, value=float(record["unit_price"])
                    )
                    category = st.text_input("Category", value=record["category"] or "")
                    description = st.text_area("Description", value=record["description"] or "")
                    minimum_stock = st.number_input(
                        "Minimum Stock", min_value=0, value=int(record["minimum_stock"])
                    )
                    supplier_name = st.text_input("Supplier Name", value=record["supplier_name"] or "")

                    submitted = st.form_submit_button("Update Part")
                    if submitted:
                        try:
                            result = update_part(
                                part_id=selected_id,
                                part_name=part_name,
                                part_code=part_code,
                                unit_price=unit_price,
                                category=category or None,
                                description=description or None,
                                minimum_stock=int(minimum_stock),
                                supplier_name=supplier_name or None,
                            )
                            if result:
                                show_success("Part updated successfully!")
                                st.rerun()
                            else:
                                show_error("Part not found.")
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No parts available.")

    with tab4:
        st.subheader("Delete Spare Part")
        parts = get_all_parts()
        if parts:
            part_ids = [p["part_id"] for p in parts]
            delete_id = st.selectbox("Select Part ID", part_ids, key="delete_part_id")
            confirm = st.checkbox("Confirm deletion")

            if st.button("Delete Part", disabled=not confirm):
                try:
                    result = delete_part(delete_id)
                    if result:
                        show_success("Part deleted successfully!")
                        st.rerun()
                    else:
                        show_error("Part not found.")
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No parts available.")
