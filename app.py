import streamlit as st 
from services.customer_service import (
    add_customer,
    get_all_customers,
    get_customer_by_id,
    update_customer,
    delete_customer
)
from services.vehicle_service import (
    add_vehicle,
    get_all_vehicles,
    get_vehicle_by_id,
    get_vehicles_by_customer,
    update_vehicle,
    delete_vehicle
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
    st.title("🚗 Vehicle Management")
    st.write("Register and manage customer vehicles.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Vehicle",
        "📋 View Vehicles",
        "✏️ Update Vehicle",
        "🗑️ Delete Vehicle"
    ])

    # ADD VEHICLE
    with tab1:
        st.subheader("Register New Vehicle")

        with st.form("add_vehicle_form"):
            customer_id = st.number_input(
                "Customer ID", min_value=1, step=1
            )
            reg_no = st.text_input("Registration Number")
            make = st.text_input("Vehicle Make")
            model = st.text_input("Vehicle Model")
            year = st.number_input(
                "Manufacturing Year",
                min_value=1886, max_value=2100,
                value=2024
            )
            fuel = st.selectbox(
                "Fuel Type",
                ["PETROL", "DIESEL", "CNG",
                 "ELECTRIC", "HYBRID", "OTHER"]
            )
            color = st.text_input("Color")
            chassis = st.text_input("Chassis Number")

            submit = st.form_submit_button("Add Vehicle")

            if submit:
                try:
                    vehicle_id = add_vehicle(
                        int(customer_id), reg_no, make, model,
                        int(year), fuel, color, chassis
                    )
                    st.success(
                        f"Vehicle registered! ID: {vehicle_id}"
                    )
                except Exception as e:
                    st.error(str(e))

    # VIEW VEHICLES
    with tab2:
        st.subheader("All Registered Vehicles")

        try:
            vehicles = get_all_vehicles()

            if vehicles:
                st.dataframe(
                    vehicles,
                    column_config={
                        0: "Vehicle ID",
                        1: "Customer ID",
                        2: "Registration Number",
                        3: "Make",
                        4: "Model",
                        5: "Year",
                        6: "Fuel",
                        7: "Color",
                        8: "Chassis Number"
                    },
                    use_container_width=True
                )
                st.success(f"Total Vehicles: {len(vehicles)}")
            else:
                st.info("No vehicles registered yet.")

        except Exception as e:
            st.error(str(e))

    # UPDATE VEHICLE
    with tab3:
        st.subheader("Update Vehicle Details")

        vehicle_id = st.number_input(
            "Vehicle ID",
            min_value=1, step=1, key="update_vehicle_id"
        )

        if st.button("Find Vehicle"):
            try:
                vehicle = get_vehicle_by_id(int(vehicle_id))
                if vehicle:
                    st.session_state["edit_vehicle"] = vehicle
                else:
                    st.warning("Vehicle not found.")
            except Exception as e:
                st.error(str(e))

        vehicle = st.session_state.get("edit_vehicle")

        if vehicle and vehicle[0] == vehicle_id:
            with st.form("update_vehicle_form"):
                customer_id = st.number_input(
                    "Customer ID",
                    min_value=1,
                    value=int(vehicle[1])
                )
                reg_no = st.text_input("Registration Number", value=vehicle[2] or "")
                make = st.text_input("Make", value=vehicle[3] or "")
                model = st.text_input("Model", value=vehicle[4] or "")
                year = st.number_input(
                    "Manufacturing Year",
                    min_value=1886, max_value=2100,
                    value=int(vehicle[5] or 2024)
                )
                fuels = ["PETROL", "DIESEL", "CNG",
                         "ELECTRIC", "HYBRID", "OTHER"]
                current_fuel = vehicle[6] or "OTHER"
                fuel = st.selectbox(
                    "Fuel Type",
                    fuels,
                    index=fuels.index(current_fuel)
                )
                color = st.text_input("Color", value=vehicle[7] or "")
                chassis = st.text_input("Chassis Number", value=vehicle[8] or "")

                save = st.form_submit_button("Save Changes")

                if save:
                    try:
                        update_vehicle(
                            int(vehicle_id), int(customer_id),
                            reg_no, make, model, int(year),
                            fuel, color, chassis
                        )
                        st.success("Vehicle updated successfully!")
                        st.session_state.pop("edit_vehicle", None)
                    except Exception as e:
                        st.error(str(e))

    # DELETE VEHICLE
    with tab4:
        st.subheader("Delete Vehicle")

        delete_id = st.number_input(
            "Vehicle ID to Delete",
            min_value=1, step=1, key="delete_vehicle_id"
        )

        confirm = st.checkbox("Confirm vehicle deletion")

        if st.button("Delete Vehicle", type="primary"):
            if confirm:
                try:
                    deleted_id = delete_vehicle(int(delete_id))
                    st.success(f"Vehicle {deleted_id} deleted!")
                except Exception as e:
                    st.error(str(e))
            else:
                st.warning("Please confirm before deleting.")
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
