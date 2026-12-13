"""Customer Management page with Pandas search/sort and profile cards."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_success, show_warning
from frontend.components.tables import render_searchable_table
from frontend.utils.helpers import format_datetime, format_null, records_to_dataframe
from frontend.utils.session import invalidate_dashboard_cache
from services.customer_service import (
    add_customer,
    delete_customer,
    get_all_customers,
    get_customer_by_id,
    update_customer,
)

CUSTOMER_COLUMNS = (
    "customer_id",
    "full_name",
    "phone",
    "email",
    "address",
    "city",
    "created_at",
)


def render() -> None:
    """Render the Customer Management page."""
    render_page_header(
        "Customers",
        subtitle="Manage vehicle owners, contact details, and customer profiles.",
        breadcrumb="Navigation / Customers",
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Customer",
        "📋 View Customers",
        "✏️ Update Customer",
        "🗑️ Delete Customer",
    ])

    with tab1:
        st.subheader("Register New Customer")
        with st.form("add_customer_form"):
            name = st.text_input("Full Name")
            phone = st.text_input("Phone Number")
            email = st.text_input("Email")
            address = st.text_input("Address")
            city = st.text_input("City")

            submit = st.form_submit_button("Add Customer")
            if submit:
                try:
                    customer_id = add_customer(name, phone, email, address, city)
                    invalidate_dashboard_cache()
                    show_success(f"Customer added successfully! ID: {customer_id}")
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Customers")
        if st.button("Refresh Customers"):
            st.rerun()

        try:
            customers = get_all_customers()
            cities = sorted({(c[5] or "-") for c in customers if c[5]})
            selected_city = st.selectbox("Filter by City", ["ALL"] + cities, key="customer_city_filter")
            city_filtered = (
                customers if selected_city == "ALL" else [c for c in customers if c[5] == selected_city]
            )
            df = records_to_dataframe(
                city_filtered,
                columns=CUSTOMER_COLUMNS,
                labels={"customer_id": "Customer ID", "created_at": "Created At"},
                datetime_fields=("created_at",),
            )
            filtered = render_searchable_table(
                df,
                search_label="Search Customers (Name, Phone, Email, City)",
                search_key="customer_table_search",
                empty_message="No customers found.",
                sort_options=["Customer ID", "Full Name", "City"],
            )
            if not filtered.empty:
                show_success(f"Showing {len(filtered)} of {len(customers)} Customers")

            if customers:
                with st.expander("Customer Profile Details"):
                    customer_map = {c[0]: c for c in customers}
                    selected_cid = st.selectbox(
                        "Select Customer",
                        list(customer_map.keys()),
                        format_func=lambda cid: f"{cid} - {customer_map[cid][1]} ({customer_map[cid][2]})",
                        key="customer_profile_select",
                    )
                    profile = get_customer_by_id(int(selected_cid))
                    if profile:
                        render_detail_card(
                            f"Customer #{profile[0]} — {format_null(profile[1])}",
                            [
                                ("Customer ID", profile[0]),
                                ("Full Name", profile[1]),
                                ("Phone", profile[2]),
                                ("Email", profile[3]),
                                ("Address", profile[4]),
                                ("City", profile[5]),
                                ("Registered On", format_datetime(profile[6])),
                            ],
                        )
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Update Customer Details")
        customer_id = st.number_input(
            "Enter Customer ID",
            min_value=1,
            step=1,
            key="update_id",
        )

        if st.button("Find Customer"):
            try:
                customer = get_customer_by_id(int(customer_id))
                if customer:
                    st.session_state["edit_customer"] = customer
                else:
                    show_warning("Customer not found.")
            except Exception as exc:
                show_error(str(exc))

        customer = st.session_state.get("edit_customer")
        if customer and customer[0] == customer_id:
            with st.form("update_customer_form"):
                name = st.text_input("Full Name", value=customer[1] or "")
                phone = st.text_input("Phone", value=customer[2] or "")
                email = st.text_input("Email", value=customer[3] or "")
                address = st.text_input("Address", value=customer[4] or "")
                city = st.text_input("City", value=customer[5] or "")

                update = st.form_submit_button("Save Changes")
                if update:
                    try:
                        update_customer(int(customer_id), name, phone, email, address, city)
                        invalidate_dashboard_cache()
                        show_success("Customer updated successfully!")
                        st.session_state.pop("edit_customer", None)
                    except Exception as exc:
                        show_error(str(exc))

    with tab4:
        st.subheader("Delete Customer")
        delete_id = st.number_input(
            "Customer ID to Delete",
            min_value=1,
            step=1,
            key="delete_id",
        )
        confirm = st.checkbox("I confirm that I want to delete this customer.")

        if st.button("Delete Customer", type="primary"):
            if confirm:
                try:
                    deleted_id = delete_customer(int(delete_id))
                    invalidate_dashboard_cache()
                    show_success(f"Customer {deleted_id} deleted successfully!")
                except Exception as exc:
                    show_error(str(exc))
            else:
                show_warning("Please confirm before deleting.")
