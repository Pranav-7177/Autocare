import streamlit as st 
from services.customer_service import (
    add_customer,
    get_all_customers,
    get_customer_by_id,
    update_customer,
    delete_customer
)
st.set_page_config(
    page_title="AutoCare",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 AutoCare")
st.subheader("Vehicle Service Centre Management")

st.sidebar.title("AutoCare Menu")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Customers",
        "Vehicles",
        "Job Cards",
        "Mechanics",
        "Inventory",
        "Invoices",
        "Reports"
    ]
)

if page == "Dashboard":
    st.title("Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Customers", 0)
    c2.metric("Vehicles", 0)
    c3.metric("Active Jobs", 0)
    c4.metric("Completed Jobs", 0)

elif page == "Customers":
    st.title("👥 Customer Management")
    st.write("Manage all vehicle service centre customers.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Customer",
        "📋 View Customers",
        "✏️ Update Customer",
        "🗑️ Delete Customer"
    ])

    # ADD CUSTOMER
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
                    customer_id = add_customer(
                        name, phone, email, address, city
                    )
                    st.success(
                        f"Customer added successfully! ID: {customer_id}"
                    )
                except Exception as e:
                    st.error(str(e))

    # VIEW CUSTOMERS
    with tab2:
        st.subheader("All Customers")

        if st.button("Refresh Customers"):
            st.rerun()

        try:
            customers = get_all_customers()

            if customers:
                st.dataframe(
                    customers,
                    column_config={
                        0: "Customer ID",
                        1: "Full Name",
                        2: "Phone",
                        3: "Email",
                        4: "Address",
                        5: "City",
                        6: "Created At"
                    },
                    use_container_width=True
                )
                st.success(f"Total Customers: {len(customers)}")
            else:
                st.info("No customers found.")

        except Exception as e:
            st.error(str(e))

    # UPDATE CUSTOMER
    with tab3:
        st.subheader("Update Customer Details")

        customer_id = st.number_input(
            "Enter Customer ID",
            min_value=1,
            step=1,
            key="update_id"
        )

        if st.button("Find Customer"):
            try:
                customer = get_customer_by_id(int(customer_id))

                if customer:
                    st.session_state["edit_customer"] = customer
                else:
                    st.warning("Customer not found.")

            except Exception as e:
                st.error(str(e))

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
                        update_customer(
                            int(customer_id),
                            name, phone, email, address, city
                        )
                        st.success("Customer updated successfully!")
                        st.session_state.pop("edit_customer", None)
                    except Exception as e:
                        st.error(str(e))

    # DELETE CUSTOMER
    with tab4:
        st.subheader("Delete Customer")

        delete_id = st.number_input(
            "Customer ID to Delete",
            min_value=1,
            step=1,
            key="delete_id"
        )

        confirm = st.checkbox(
            "I confirm that I want to delete this customer."
        )

        if st.button("Delete Customer", type="primary"):
            if confirm:
                try:
                    deleted_id = delete_customer(int(delete_id))
                    st.success(
                        f"Customer {deleted_id} deleted successfully!"
                    )
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Please confirm before deleting.")
elif page == "Vehicles":
    st.title("Vehicle Management")

elif page == "Job Cards":
    st.title("Job Card Management")

elif page == "Mechanics":
    st.title("Mechanic Management")

elif page == "Inventory":
    st.title("Spare Parts Inventory")

elif page == "Invoices":
    st.title("Billing & Invoices")

elif page == "Reports":
    st.title("Service Reports")
