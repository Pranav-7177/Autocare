import streamlit as st

from database.db_connection import check_database_connection
from services.auth_service import authenticate_user, change_password
from services.customer_service import (
    add_customer,
    delete_customer,
    get_all_customers,
    get_customer_by_id,
    update_customer,
)
from services.user_service import (
    create_user,
    delete_user,
    get_all_users,
    get_user_by_id,
    reset_user_password,
    set_user_active_status,
    update_user,
)
from services.vehicle_service import (
    add_vehicle,
    delete_vehicle,
    get_all_vehicles,
    get_vehicle_by_id,
    get_vehicles_by_customer,
    update_vehicle,
)
from utils.auth import is_admin, require_role 
from services.job_service import (
    create_job_card,
    get_all_job_cards,
    get_job_by_id,
    get_jobs_by_vehicle,
    update_job_status,
    update_job_card,
    VALID_JOB_STATUSES
)
from services.mechanic_service import (
    add_mechanic,
    get_all_mechanics,
    get_mechanic_by_id,
    update_mechanic,
    delete_mechanic,
    update_mechanic_availability
)
from services.inspection_service import (
    create_inspection,
    get_all_inspections,
    get_inspection_by_id,
    get_inspections_by_job,
    update_inspection,
    delete_inspection
)
from services.estimate_service import (
    create_repair_estimate,
    get_all_estimates,
    get_estimate_by_id,
    get_estimates_by_job,
    update_repair_estimate,
    update_estimate_status,
    delete_repair_estimate
)
from services.inventory_service import (
    add_part,
    get_all_parts,
    get_part_by_id,
    update_part,
    delete_part,
    update_stock_quantity,
    get_low_stock_parts
)
from services.billing_service import (
    create_invoice,
    get_all_invoices,
    get_invoice_by_id,
    get_invoice_by_job,
    update_invoice,
    update_payment_status,
    delete_invoice,
    record_payment,
    get_payments_by_invoice,
    get_all_payments
)

from services.reports_service import (
    get_dashboard_summary,
    get_job_status_report,
    get_revenue_report,
    get_monthly_revenue_report,
    get_mechanic_performance_report,
    get_inventory_report,
    get_popular_services_report,
    get_customer_report
)
st.set_page_config(
    page_title="AutoCare",
    page_icon="🚗",
    layout="wide",
)


def ensure_database_connection(force_refresh=False):
    """Ensure DB connectivity is verified once per session and reused across reruns."""
    if (
        force_refresh
        or "db_status" not in st.session_state
        or not st.session_state["db_status"].get("connected")
    ):
        st.session_state["db_status"] = check_database_connection()

    return st.session_state["db_status"]


def render_db_status_sidebar(db_status):
    """Display the PostgreSQL connection status indicator in the Streamlit sidebar."""
    st.sidebar.subheader("Database Status")
    if db_status.get("connected"):
        st.sidebar.success(f"🟢 {db_status['message']}")
    elif db_status.get("status") == "unavailable":
        st.sidebar.error(f"🔴 {db_status['message']}")
    else:
        st.sidebar.error(f"🔴 {db_status['message']}")

    st.sidebar.caption(f"Database: `{db_status.get('database', 'autocare_db')}`")
    if st.sidebar.button("Recheck Connection", width="stretch"):
        st.session_state["db_status"] = check_database_connection()
        st.rerun()
    st.sidebar.divider()


def render_db_unavailable_banner(db_status):
    """Display a user-friendly error view instead of crashing when DB is unavailable."""
    st.title("🚗 AutoCare")
    st.subheader("Vehicle Service Centre Management")
    st.error(db_status["message"])
    if db_status.get("details"):
        st.info(db_status["details"])
    st.markdown(
        "Verify that PostgreSQL is running and `AUTOCARE_DB_PASSWORD` is configured "
        "(either in `.env` or as an environment variable), then retry the connection."
    )
    if st.button("Retry Connection", type="primary"):
        st.session_state["db_status"] = check_database_connection()
        st.rerun()


def render_login_page():
    """Render the authentication gate for unauthenticated sessions."""
    st.title("🚗 AutoCare")
    st.subheader("Vehicle Service Centre Management — Sign In")

    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", width="stretch")

            if submitted:
                try:
                    user = authenticate_user(username, password)
                    st.session_state["current_user"] = user
                    st.rerun()
                except ConnectionError as exc:
                    st.session_state["db_status"] = check_database_connection()
                    st.error(str(exc))
                except Exception as exc:
                    st.error(str(exc))


def render_sidebar(current_user):
    """Render sidebar account details, password change, logout, and navigation."""
    st.sidebar.title("AutoCare Menu")
    st.sidebar.markdown(
        f"**{current_user['full_name']}**  \n"
        f"`@{current_user['username']}` · Role: `{current_user['role']}`"
    )

    if st.sidebar.button("Logout", width="stretch"):
        st.session_state.pop("current_user", None)
        st.session_state.pop("edit_customer", None)
        st.session_state.pop("edit_user", None)
        st.rerun()

    with st.sidebar.expander("Change Password"):
        with st.form("change_password_form", clear_on_submit=True):
            current_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password")
            confirm_pw = st.text_input("Confirm New Password", type="password")
            pw_submit = st.form_submit_button("Update Password")

            if pw_submit:
                if new_pw != confirm_pw:
                    st.error("New passwords do not match.")
                else:
                    try:
                        change_password(
                            current_user["user_id"],
                            current_pw,
                            new_pw,
                        )
                        st.success("Password updated successfully!")
                    except Exception as exc:
                        st.error(str(exc))

    menu_items = [
        "Dashboard",
        "Customers",
        "Vehicles",
        "Job Cards",
        "Mechanics",
        "Inspection",
        "Estimates",
        "Inventory",
        "Invoices",
        "Reports",
    ]
    if is_admin(current_user):
        menu_items.append("Users")

    return st.sidebar.radio("Navigation", menu_items)


def render_users_page(current_user):
    """Render the Admin-only Users Management module."""
    require_role(current_user, "ADMIN")

    st.title("🔐 User Management")
    st.write("Manage AutoCare staff and administrator accounts.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "➕ Add User",
        "📋 View Users",
        "✏️ Update User",
        "🔑 Reset Password",
        "⚙️ Status & Delete",
    ])

    with tab1:
        st.subheader("Create New User")
        with st.form("add_user_form", clear_on_submit=True):
            username = st.text_input("Username", key="add_user_username")
            full_name = st.text_input("Full Name", key="add_user_full_name")
            email = st.text_input("Email (optional)", key="add_user_email")
            role = st.selectbox("Role", ["STAFF", "ADMIN"], key="add_user_role")
            password = st.text_input("Password", type="password", key="add_user_password")
            confirm_password = st.text_input("Confirm Password", type="password", key="add_user_confirm_password")
            is_active = st.checkbox("Active Account", value=True, key="add_user_is_active")
            submit = st.form_submit_button("Create User")

            if submit:
                if password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        user_id = create_user(
                            username=username,
                            password=password,
                            full_name=full_name,
                            email=email or None,
                            role=role,
                            is_active=is_active,
                        )
                        st.success(f"User created successfully! ID: {user_id}")
                    except Exception as exc:
                        st.error(str(exc))

    with tab2:
        st.subheader("All Users")
        col_refresh, col_filter = st.columns([1, 3])
        with col_refresh:
            if st.button("Refresh Users"):
                st.rerun()
        with col_filter:
            include_inactive = st.checkbox("Include inactive users", value=True)

        try:
            users = get_all_users(include_inactive=include_inactive)
            if users:
                st.dataframe(users, width="stretch")
                st.success(f"Total Users: {len(users)}")
            else:
                st.info("No users found.")
        except Exception as exc:
            st.error(str(exc))

    with tab3:
        st.subheader("Update User Details")
        user_id = st.number_input(
            "Enter User ID",
            min_value=1,
            step=1,
            key="update_user_id",
        )

        if st.button("Find User"):
            try:
                user = get_user_by_id(int(user_id))
                if user:
                    st.session_state["edit_user"] = user
                else:
                    st.session_state.pop("edit_user", None)
                    st.warning("User not found.")
            except Exception as exc:
                st.error(str(exc))

        user_to_edit = st.session_state.get("edit_user")
        if user_to_edit and user_to_edit["user_id"] == user_id:
            with st.form("update_user_form"):
                st.text_input(
                    "Username",
                    value=user_to_edit["username"],
                    disabled=True,
                    key="update_user_username",
                )
                full_name = st.text_input(
                    "Full Name",
                    value=user_to_edit["full_name"] or "",
                    key="update_user_full_name",
                )
                email = st.text_input(
                    "Email",
                    value=user_to_edit["email"] or "",
                    key="update_user_email",
                )
                role_options = ["STAFF", "ADMIN"]
                role = st.selectbox(
                    "Role",
                    role_options,
                    index=role_options.index(user_to_edit["role"]),
                    key="update_user_role",
                )
                is_active = st.checkbox(
                    "Active Account",
                    value=bool(user_to_edit["is_active"]),
                    key="update_user_is_active",
                )
                update_submit = st.form_submit_button("Save Changes")

                if update_submit:
                    if (
                        user_to_edit["user_id"] == current_user["user_id"]
                        and (not is_active or role != "ADMIN")
                    ):
                        st.error(
                            "You cannot deactivate or demote your own logged-in admin account."
                        )
                    else:
                        try:
                            updated = update_user(
                                user_id=int(user_id),
                                full_name=full_name,
                                email=email or None,
                                role=role,
                                is_active=is_active,
                            )
                            st.session_state["edit_user"] = updated
                            st.success("User updated successfully!")
                        except Exception as exc:
                            st.error(str(exc))

    with tab4:
        st.subheader("Reset User Password")
        with st.form("reset_password_form", clear_on_submit=True):
            reset_id = st.number_input(
                "User ID",
                min_value=1,
                step=1,
                key="reset_pw_user_id",
            )
            new_pw = st.text_input("New Password", type="password")
            confirm_pw = st.text_input("Confirm New Password", type="password")
            reset_submit = st.form_submit_button("Reset Password")

            if reset_submit:
                if new_pw != confirm_pw:
                    st.error("Passwords do not match.")
                else:
                    try:
                        reset_user_password(int(reset_id), new_pw)
                        st.success(f"Password reset for user ID {int(reset_id)}.")
                    except Exception as exc:
                        st.error(str(exc))

    with tab5:
        st.subheader("Activate / Deactivate User")
        status_id = st.number_input(
            "User ID",
            min_value=1,
            step=1,
            key="status_user_id",
        )
        col_act, col_deact = st.columns(2)
        with col_act:
            if st.button("Activate User", width="stretch"):
                try:
                    updated = set_user_active_status(int(status_id), True)
                    st.success(f"User {updated['username']} activated.")
                except Exception as exc:
                    st.error(str(exc))
        with col_deact:
            if st.button("Deactivate User", width="stretch"):
                if int(status_id) == current_user["user_id"]:
                    st.error("You cannot deactivate your own logged-in account.")
                else:
                    try:
                        updated = set_user_active_status(int(status_id), False)
                        st.success(f"User {updated['username']} deactivated.")
                    except Exception as exc:
                        st.error(str(exc))

        st.divider()
        st.subheader("Delete User")
        delete_id = st.number_input(
            "User ID to Delete",
            min_value=1,
            step=1,
            key="delete_user_id",
        )
        confirm_delete = st.checkbox(
            "I confirm that I want to delete this user.",
            key="confirm_delete_user",
        )
        if st.button("Delete User", type="primary"):
            if not confirm_delete:
                st.warning("Please confirm before deleting.")
            elif int(delete_id) == current_user["user_id"]:
                st.error("You cannot delete your own logged-in account.")
            else:
                try:
                    delete_user(int(delete_id))
                    st.success(f"User {int(delete_id)} deleted successfully!")
                except Exception as exc:
                    st.error(str(exc))


db_status = ensure_database_connection()
render_db_status_sidebar(db_status)

if not db_status.get("connected"):
    render_db_unavailable_banner(db_status)
    st.stop()

current_user = st.session_state.get("current_user")
if not current_user:
    render_login_page()
    st.stop()

st.title("🚗 AutoCare")
st.subheader("Vehicle Service Centre Management")

page = render_sidebar(current_user)

if page == "Dashboard":
    st.title("Dashboard")

    try:
        summary = get_dashboard_summary()
        job_statuses = {
            row["job_status"]: int(row["total_jobs"])
            for row in get_job_status_report()
        }
        completed_jobs = job_statuses.get("COMPLETED", 0) + job_statuses.get("CLOSED", 0)
        active_jobs = sum(
            count
            for status, count in job_statuses.items()
            if status not in {"COMPLETED", "CLOSED", "CANCELLED"}
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Customers", summary["total_customers"])
        c2.metric("Vehicles", summary["total_vehicles"])
        c3.metric("Active Jobs", active_jobs)
        c4.metric("Completed Jobs", completed_jobs)
    except Exception as e:
        st.error(f"Unable to load dashboard metrics: {e}")

elif page == "Customers":
    st.title("👥 Customer Management")
    st.write("Manage all vehicle service centre customers.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Customer",
        "📋 View Customers",
        "✏️ Update Customer",
        "🗑️ Delete Customer",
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
                        6: "Created At",
                    },
                    width="stretch",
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
            key="update_id",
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
            key="delete_id",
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
                    width="stretch"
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
    st.title("📝 Job Card Management")
    st.write("Create and track vehicle service jobs.")

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Create Job",
        "📋 View Jobs",
        "🔄 Update Status",
        "✏️ Edit Job"
    ])

    # CREATE JOB CARD
    with tab1:
        st.subheader("Create New Job Card")

        with st.form("create_job_form"):
            vehicle_id = st.number_input(
                "Vehicle ID", min_value=1, step=1
            )
            complaint = st.text_area("Customer Complaint")
            service = st.selectbox(
                "Service Type",
                ["General Service", "Repair", "Oil Change",
                 "Engine Repair", "Brake Service", "Other"]
            )
            odometer = st.number_input(
                "Odometer Reading", min_value=0, step=1
            )
            delivery = st.date_input("Expected Delivery Date")
            notes = st.text_area("Additional Notes")

            submit = st.form_submit_button("Create Job Card")

            if submit:
                try:
                    result = create_job_card(
                        int(vehicle_id),
                        complaint,
                        service,
                        int(odometer),
                        delivery,
                        notes=notes
                    )
                    st.success(
                        f"Job created! ID: {result[0]}, "
                        f"Job Number: {result[1]}"
                    )
                except Exception as e:
                    st.error(str(e))

    # VIEW JOB CARDS
    with tab2:
        st.subheader("All Job Cards")

        try:
            jobs = get_all_job_cards()

            if jobs:
                st.dataframe(
                    jobs,
                    width="stretch"
                )
                st.success(f"Total Job Cards: {len(jobs)}")
            else:
                st.info("No job cards available.")

        except Exception as e:
            st.error(str(e))

    # UPDATE JOB STATUS
    with tab3:
        st.subheader("Update Job Status")

        job_id = st.number_input(
            "Job ID", min_value=1, step=1,
            key="status_job_id"
        )

        new_status = st.selectbox(
            "Select New Status",
            sorted(VALID_JOB_STATUSES)
        )

        if st.button("Update Status"):
            try:
                result = update_job_status(
                    int(job_id), new_status
                )
                st.success(
                    f"Job {result} status updated to {new_status}"
                )
            except Exception as e:
                st.error(str(e))

    # EDIT JOB DETAILS
    with tab4:
        st.subheader("Edit Job Card")

        edit_id = st.number_input(
            "Enter Job ID",
            min_value=1, step=1,
            key="edit_job_id"
        )

        if st.button("Find Job"):
            try:
                job = get_job_by_id(int(edit_id))
                if job:
                    st.session_state["edit_job"] = job
                else:
                    st.warning("Job card not found.")
            except Exception as e:
                st.error(str(e))

        job = st.session_state.get("edit_job")

        if job and job[0] == edit_id:
            # job_cards column positions should be checked
            st.info("Job card found. Enter the updated details.")

            with st.form("edit_job_form"):
                complaint = st.text_area(
                    "Customer Complaint",
                    value=job[4] or ""
                )
                service = st.text_input(
                    "Service Type",
                    value=job[5] or ""
                )
                odometer = st.number_input(
                    "Odometer Reading",
                    min_value=0,
                    value=int(job[6] or 0)
                )
                delivery = st.date_input(
                    "Expected Delivery Date",
                    value=job[9]
                )
                notes = st.text_area("Notes", value=job[11] or "")

                save = st.form_submit_button("Save Changes")

                if save:
                    try:
                        update_job_card(
                            int(edit_id),
                            complaint,
                            service,
                            int(odometer),
                            delivery,
                            notes
                        )
                        st.success("Job card updated!")
                        st.session_state.pop("edit_job", None)
                    except Exception as e:
                        st.error(str(e))
elif page == "Mechanics":
    st.title("🔧 Mechanics Management")
    st.write("Manage your service centre mechanics")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Mechanic",
        "View Mechanics",
        "Update Mechanic",
        "Delete Mechanic"
    ])

    # ADD MECHANIC
    with tab1:
        st.subheader("Register New Mechanic")

        with st.form("add_mechanic_form"):
            name = st.text_input("Full Name")
            phone = st.text_input("Phone Number")
            specialization = st.text_input("Specialization")
            experience = st.number_input(
                "Experience (Years)", min_value=0, step=1
            )
            available = st.checkbox("Available", value=True)

            submitted = st.form_submit_button("Add Mechanic")

            if submitted:
                try:
                    mechanic_id = add_mechanic(
                        full_name=name,
                        phone=phone,
                        specialization=specialization,
                        experience_years=int(experience),
                        is_available=available
                    )
                    st.success(f"Mechanic added! ID: {mechanic_id}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    # VIEW MECHANICS
    with tab2:
        st.subheader("All Mechanics")

        mechanics = get_all_mechanics()

        if mechanics:
            st.dataframe(
                mechanics,
                width="stretch"
            )
        else:
            st.info("No mechanics found.")

    # UPDATE MECHANIC
    with tab3:
        st.subheader("Update Mechanic")

        mechanics = get_all_mechanics()

        if mechanics:
            mechanic_ids = [m[0] for m in mechanics]

            selected_id = st.selectbox(
                "Select Mechanic ID", mechanic_ids
            )

            record = get_mechanic_by_id(selected_id)

            if record:
                with st.form("update_mechanic_form"):
                    name = st.text_input("Full Name", value=record[2])
                    phone = st.text_input("Phone", value=record[3])
                    specialization = st.text_input(
                        "Specialization", value=record[4] or ""
                    )
                    experience = st.number_input(
                        "Experience",
                        min_value=0,
                        value=record[5] or 0
                    )
                    available = st.checkbox(
                        "Available", value=bool(record[6])
                    )

                    submitted = st.form_submit_button("Update Mechanic")

                    if submitted:
                        try:
                            update_mechanic(
                                mechanic_id=selected_id,
                                full_name=name,
                                phone=phone,
                                specialization=specialization,
                                experience_years=int(experience),
                                is_available=available
                            )
                            st.success("Mechanic updated successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))
        else:
            st.info("No mechanics available.")

    # DELETE MECHANIC
    with tab4:
        st.subheader("Delete Mechanic")

        mechanics = get_all_mechanics()

        if mechanics:
            mechanic_ids = [m[0] for m in mechanics]

            delete_id = st.selectbox(
                "Select Mechanic ID", mechanic_ids,
                key="delete_mechanic"
            )

            confirm = st.checkbox("Confirm deletion")

            if st.button("Delete Mechanic", disabled=not confirm):
                try:
                    delete_mechanic(delete_id)
                    st.success("Mechanic deleted successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
        else:
            st.info("No mechanics available.")
elif page == "Inspection":
    st.title("🔍 Inspection Management")
    st.write("Manage vehicle inspection records")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Inspection",
        "View Inspections",
        "Update Inspection",
        "Delete Inspection"
    ])

    # ADD INSPECTION
    with tab1:
        st.subheader("Create New Inspection")

        mechanics = get_all_mechanics()
        mechanic_options = [None] + [m[0] for m in mechanics]
        mechanic_labels = {
            m[0]: f"{m[0]} - {m[2]}" for m in mechanics
        }

        with st.form("add_inspection_form"):
            job_id = st.number_input(
                "Job ID", min_value=1, step=1
            )
            inspected_by = st.selectbox(
                "Inspected By (Mechanic)",
                mechanic_options,
                format_func=lambda mid: "Unassigned" if mid is None else mechanic_labels.get(mid, str(mid)),
            )

            engine = st.text_input("Engine Condition")
            brake = st.text_input("Brake Condition")
            tyre = st.text_input("Tyre Condition")
            battery = st.text_input("Battery Condition")
            oil = st.text_input("Oil Condition")
            electrical = st.text_input("Electrical Condition")

            findings = st.text_area("Additional Findings")
            repairs = st.text_area("Recommended Repairs")
            remarks = st.text_area("Remarks")

            submitted = st.form_submit_button("Create Inspection")

            if submitted:
                try:
                    inspection_id = create_inspection(
                        job_id=int(job_id),
                        inspected_by=inspected_by,
                        engine_condition=engine or None,
                        brake_condition=brake or None,
                        tyre_condition=tyre or None,
                        battery_condition=battery or None,
                        oil_condition=oil or None,
                        electrical_condition=electrical or None,
                        additional_findings=findings or None,
                        recommended_repairs=repairs or None,
                        remarks=remarks or None
                    )

                    st.success(
                        f"Inspection created! ID: {inspection_id}"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    # VIEW INSPECTIONS
    with tab2:
        st.subheader("All Inspection Records")

        inspections = get_all_inspections()

        if inspections:
            st.dataframe(
                inspections,
                width="stretch"
            )

            search_job = st.number_input(
                "Search Inspections by Job ID",
                min_value=1,
                step=1,
                key="inspection_job_search"
            )

            if st.button("Search by Job ID"):
                try:
                    records = get_inspections_by_job(
                        int(search_job)
                    )

                    if records:
                        st.dataframe(
                            records,
                            width="stretch"
                        )
                    else:
                        st.info("No inspections found for this job.")

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No inspections found.")

    # UPDATE INSPECTION
    with tab3:
        st.subheader("Update Inspection")

        inspections = get_all_inspections()

        if inspections:
            inspection_ids = [i[0] for i in inspections]

            selected_id = st.selectbox(
                "Select Inspection ID",
                inspection_ids
            )

            record = get_inspection_by_id(selected_id)

            if record:
                with st.form("update_inspection_form"):

                    engine = st.text_input("Engine Condition", value=record[3] or "")
                    brake = st.text_input("Brake Condition", value=record[4] or "")
                    tyre = st.text_input("Tyre Condition", value=record[5] or "")
                    battery = st.text_input("Battery Condition", value=record[6] or "")
                    oil = st.text_input("Oil Condition", value=record[7] or "")
                    electrical = st.text_input("Electrical Condition", value=record[8] or "")

                    findings = st.text_area("Additional Findings", value=record[9] or "")
                    repairs = st.text_area("Recommended Repairs", value=record[10] or "")
                    remarks = st.text_area("Remarks", value=record[12] or "")

                    submitted = st.form_submit_button(
                        "Update Inspection"
                    )

                    if submitted:
                        try:
                            update_inspection(
                                inspection_id=selected_id,
                                engine_condition=engine or None,
                                brake_condition=brake or None,
                                tyre_condition=tyre or None,
                                battery_condition=battery or None,
                                oil_condition=oil or None,
                                electrical_condition=electrical or None,
                                additional_findings=findings or None,
                                recommended_repairs=repairs or None,
                                remarks=remarks or None
                            )

                            st.success(
                                "Inspection updated successfully!"
                            )
                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

        else:
            st.info("No inspections available.")

    # DELETE INSPECTION
    with tab4:
        st.subheader("Delete Inspection")

        inspections = get_all_inspections()

        if inspections:
            inspection_ids = [i[0] for i in inspections]

            delete_id = st.selectbox(
                "Select Inspection ID",
                inspection_ids,
                key="delete_inspection"
            )

            confirm = st.checkbox(
                "Confirm deletion",
                key="confirm_inspection_delete"
            )

            if st.button(
                "Delete Inspection",
                disabled=not confirm
            ):
                try:
                    delete_inspection(delete_id)

                    st.success(
                        "Inspection deleted successfully!"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No inspections available.")
elif page == "Estimates":
    st.title("💰 Estimate Management")
    st.write("Manage vehicle repair estimates")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Estimate",
        "View Estimates",
        "Update Estimate",
        "Delete Estimate"
    ])

    # ADD ESTIMATE
    with tab1:
        st.subheader("Create New Estimate")

        with st.form("add_estimate_form"):
            job_id = st.number_input(
                "Job ID", min_value=1, step=1
            )

            labour_cost = st.number_input(
                "Labour Cost", min_value=0.0
            )
            parts_cost = st.number_input(
                "Parts Cost", min_value=0.0
            )
            other_charges = st.number_input(
                "Other Charges", min_value=0.0
            )
            tax_amount = st.number_input(
                "Tax Amount", min_value=0.0
            )

            valid_until = st.date_input("Valid Until")
            notes = st.text_area("Notes")

            submitted = st.form_submit_button("Create Estimate")

            if submitted:
                try:
                    estimate_id = create_repair_estimate(
                        job_id=int(job_id),
                        labour_cost=labour_cost,
                        parts_cost=parts_cost,
                        other_charges=other_charges,
                        tax_amount=tax_amount,
                        valid_until=valid_until,
                        notes=notes or None
                    )

                    st.success(
                        f"Estimate created! ID: {estimate_id}"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    # VIEW ESTIMATES
    with tab2:
        st.subheader("All Repair Estimates")

        estimates = get_all_estimates()

        if estimates:
            st.dataframe(
                estimates,
                width="stretch"
            )

            search_job = st.number_input(
                "Search by Job ID",
                min_value=1,
                step=1,
                key="estimate_job_search"
            )

            if st.button("Search Estimates"):
                try:
                    records = get_estimates_by_job(
                        int(search_job)
                    )

                    if records:
                        st.dataframe(
                            records,
                            width="stretch"
                        )
                    else:
                        st.info("No estimates found.")

                except Exception as e:
                    st.error(str(e))

            st.subheader("Update Estimate Status")

            estimate_ids = [
                e["estimate_id"] for e in estimates
            ]

            status_id = st.selectbox(
                "Select Estimate ID",
                estimate_ids,
                key="status_estimate_id"
            )

            new_status = st.selectbox(
                "New Status",
                ["DRAFT", "SENT", "APPROVED", "REJECTED", "REVISED"]
            )

            if st.button("Update Status"):
                try:
                    result = update_estimate_status(
                        status_id, new_status
                    )

                    if result:
                        st.success("Estimate status updated!")
                        st.rerun()
                    else:
                        st.error("Estimate not found.")

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No estimates found.")

    # UPDATE ESTIMATE
    with tab3:
        st.subheader("Update Estimate Details")

        estimates = get_all_estimates()

        if estimates:
            estimate_ids = [
                e["estimate_id"] for e in estimates
            ]

            selected_id = st.selectbox(
                "Select Estimate ID",
                estimate_ids,
                key="update_estimate_id"
            )

            record = get_estimate_by_id(selected_id)

            if record:
                with st.form("update_estimate_form"):

                    labour_cost = st.number_input(
                        "Labour Cost",
                        min_value=0.0,
                        value=float(record["labour_cost"])
                    )

                    parts_cost = st.number_input(
                        "Parts Cost",
                        min_value=0.0,
                        value=float(record["parts_cost"])
                    )

                    other_charges = st.number_input(
                        "Other Charges",
                        min_value=0.0,
                        value=float(record["other_charges"])
                    )

                    tax_amount = st.number_input(
                        "Tax Amount",
                        min_value=0.0,
                        value=float(record["tax_amount"])
                    )

                    valid_until = st.date_input(
                        "Valid Until",
                        value=record["valid_until"]
                    )

                    notes = st.text_area(
                        "Notes",
                        value=record["notes"] or ""
                    )

                    submitted = st.form_submit_button(
                        "Update Estimate"
                    )

                    if submitted:
                        try:
                            result = update_repair_estimate(
                                estimate_id=selected_id,
                                labour_cost=labour_cost,
                                parts_cost=parts_cost,
                                other_charges=other_charges,
                                tax_amount=tax_amount,
                                valid_until=valid_until,
                                notes=notes or None
                            )

                            if result:
                                st.success(
                                    "Estimate updated successfully!"
                                )
                                st.rerun()
                            else:
                                st.error("Estimate not found.")

                        except Exception as e:
                            st.error(str(e))

        else:
            st.info("No estimates available.")

    # DELETE ESTIMATE
    with tab4:
        st.subheader("Delete Estimate")

        estimates = get_all_estimates()

        if estimates:
            estimate_ids = [
                e["estimate_id"] for e in estimates
            ]

            delete_id = st.selectbox(
                "Select Estimate ID",
                estimate_ids,
                key="delete_estimate"
            )

            confirm = st.checkbox("Confirm deletion")

            if st.button(
                "Delete Estimate",
                disabled=not confirm
            ):
                try:
                    result = delete_repair_estimate(delete_id)

                    if result:
                        st.success(
                            "Estimate deleted successfully!"
                        )
                        st.rerun()
                    else:
                        st.error("Estimate not found.")

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No estimates available.")

elif page == "Inventory":
    st.title("📦 Inventory Management")
    st.write("Manage spare parts and stock records")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Part",
        "View Inventory",
        "Update Part",
        "Delete Part"
    ])

    # ADD PART
    with tab1:
        st.subheader("Add New Spare Part")

        with st.form("add_part_form"):
            part_name = st.text_input("Part Name")
            part_code = st.text_input("Part Code")
            unit_price = st.number_input(
                "Unit Price", min_value=0.0
            )
            category = st.text_input("Category")
            description = st.text_area("Description")
            stock_quantity = st.number_input(
                "Initial Stock Quantity", min_value=0, step=1
            )
            minimum_stock = st.number_input(
                "Minimum Stock Level", min_value=0, step=1
            )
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
                        supplier_name=supplier_name or None
                    )

                    st.success(f"Part added successfully! ID: {part_id}")
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    # VIEW INVENTORY
    with tab2:
        st.subheader("All Spare Parts")

        parts = get_all_parts()

        if parts:
            st.dataframe(
                parts,
                width="stretch"
            )

            st.subheader("Low Stock Parts")

            low_stock = get_low_stock_parts()

            if low_stock:
                st.dataframe(
                    low_stock,
                    width="stretch"
                )
            else:
                st.success("No low stock items.")

            st.divider()

            st.subheader("Update Stock Quantity")

            part_ids = [p["part_id"] for p in parts]

            selected_part = st.selectbox(
                "Select Part ID",
                part_ids,
                key="stock_part_id"
            )

            movement_type = st.selectbox(
                "Movement Type",
                ["IN", "OUT", "ADJUSTMENT"]
            )

            quantity = st.number_input(
                "Quantity",
                min_value=1,
                step=1,
                key="stock_quantity"
            )

            remarks = st.text_area(
                "Stock Remarks",
                key="stock_remarks"
            )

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
                        performed_by=current_user["user_id"],
                    )

                    st.success(
                        f"Stock updated! Current Quantity: {new_stock}"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No spare parts found.")

    # UPDATE PART
    with tab3:
        st.subheader("Update Spare Part")

        parts = get_all_parts()

        if parts:
            part_ids = [p["part_id"] for p in parts]

            selected_id = st.selectbox(
                "Select Part ID",
                part_ids,
                key="update_part_id"
            )

            record = get_part_by_id(selected_id)

            if record:
                with st.form("update_part_form"):

                    part_name = st.text_input(
                        "Part Name",
                        value=record["part_name"]
                    )

                    part_code = st.text_input(
                        "Part Code",
                        value=record["part_code"]
                    )

                    unit_price = st.number_input(
                        "Unit Price",
                        min_value=0.0,
                        value=float(record["unit_price"])
                    )

                    category = st.text_input(
                        "Category",
                        value=record["category"] or ""
                    )

                    description = st.text_area(
                        "Description",
                        value=record["description"] or ""
                    )

                    minimum_stock = st.number_input(
                        "Minimum Stock",
                        min_value=0,
                        value=int(record["minimum_stock"])
                    )

                    supplier_name = st.text_input(
                        "Supplier Name",
                        value=record["supplier_name"] or ""
                    )

                    submitted = st.form_submit_button(
                        "Update Part"
                    )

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
                                supplier_name=supplier_name or None
                            )

                            if result:
                                st.success(
                                    "Part updated successfully!"
                                )
                                st.rerun()
                            else:
                                st.error("Part not found.")

                        except Exception as e:
                            st.error(str(e))

        else:
            st.info("No parts available.")

    # DELETE PART
    with tab4:
        st.subheader("Delete Spare Part")

        parts = get_all_parts()

        if parts:
            part_ids = [p["part_id"] for p in parts]

            delete_id = st.selectbox(
                "Select Part ID",
                part_ids,
                key="delete_part_id"
            )

            confirm = st.checkbox("Confirm deletion")

            if st.button(
                "Delete Part",
                disabled=not confirm
            ):
                try:
                    result = delete_part(delete_id)

                    if result:
                        st.success(
                            "Part deleted successfully!"
                        )
                        st.rerun()
                    else:
                        st.error("Part not found.")

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No parts available.")
elif page == "Invoices":
    st.title("🧾 Invoice & Billing Management")
    st.write("Manage customer invoices and payments")

    tab1, tab2, tab3, tab4 = st.tabs([
        "Create Invoice",
        "View Invoices",
        "Update Invoice",
        "Delete Invoice"
    ])

    # CREATE INVOICE
    with tab1:
        st.subheader("Create New Invoice")

        with st.form("create_invoice_form"):
            job_id = st.number_input(
                "Job ID", min_value=1, step=1
            )

            labour_cost = st.number_input(
                "Labour Cost", min_value=0.0
            )
            parts_cost = st.number_input(
                "Parts Cost", min_value=0.0
            )
            other_charges = st.number_input(
                "Other Charges", min_value=0.0
            )
            tax_amount = st.number_input(
                "Tax Amount", min_value=0.0
            )
            discount = st.number_input(
                "Discount", min_value=0.0
            )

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
                        notes=notes or None
                    )

                    st.success(
                        f"Invoice created successfully! ID: {invoice_id}"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

    # VIEW INVOICES
    with tab2:
        st.subheader("All Invoices")

        invoices = get_all_invoices()

        if invoices:
            st.dataframe(
                invoices,
                width="stretch"
            )

            st.subheader("Search Invoice by Job ID")

            search_job = st.number_input(
                "Enter Job ID",
                min_value=1,
                step=1,
                key="invoice_search_job"
            )

            if st.button("Search Invoice"):
                try:
                    record = get_invoice_by_job(
                        int(search_job)
                    )

                    if record:
                        st.write(record)
                    else:
                        st.info("No invoice found.")

                except Exception as e:
                    st.error(str(e))

            st.divider()

            st.subheader("Record Payment")

            invoice_ids = [
                i["invoice_id"] for i in invoices
            ]

            selected_invoice = st.selectbox(
                "Select Invoice",
                invoice_ids
            )

            amount = st.number_input(
                "Payment Amount",
                min_value=0.01
            )

            payment_method = st.selectbox(
                "Payment Method",
                ["CASH", "UPI", "CARD", "BANK_TRANSFER", "OTHER"]
            )

            transaction_reference = st.text_input(
                "Transaction Reference"
            )

            received_by = st.number_input(
                "Received By (User ID)",
                min_value=1,
                step=1
            )

            remarks = st.text_area("Payment Remarks")

            if st.button("Record Payment"):
                try:
                    payment_id = record_payment(
                        invoice_id=selected_invoice,
                        amount=amount,
                        payment_method=payment_method,
                        transaction_reference=transaction_reference or None,
                        received_by=int(received_by),
                        remarks=remarks or None
                    )

                    st.success(
                        f"Payment recorded! ID: {payment_id}"
                    )
                    st.rerun()

                except Exception as e:
                    st.error(str(e))

            st.divider()

            st.subheader("Payment Records")

            if st.button("View All Payments"):
                payments = get_all_payments()

                if payments:
                    st.dataframe(
                        payments,
                        width="stretch"
                    )
                else:
                    st.info("No payments found.")

            if st.button("View Payments for Selected Invoice"):
                payments = get_payments_by_invoice(
                    selected_invoice
                )

                if payments:
                    st.dataframe(
                        payments,
                        width="stretch"
                    )
                else:
                    st.info("No payments found.")

            st.divider()

            st.subheader("Update Payment Status")

            payments = get_all_payments()

            if payments:
                payment_ids = [
                    p["payment_id"] for p in payments
                ]

                selected_payment = st.selectbox(
                    "Select Payment ID",
                    payment_ids
                )

                new_status = st.selectbox(
                    "New Payment Status",
                    ["SUCCESS", "PENDING", "FAILED", "REFUNDED"]
                )

                if st.button("Update Payment Status"):
                    try:
                        result = update_payment_status(
                            selected_payment,
                            new_status
                        )

                        st.success(
                            f"Payment status updated! Invoice status: {result}"
                        )
                        st.rerun()

                    except Exception as e:
                        st.error(str(e))

        else:
            st.info("No invoices found.")

    # UPDATE INVOICE
    with tab3:
        st.subheader("Update Invoice")

        invoices = get_all_invoices()

        if invoices:
            invoice_ids = [
                i["invoice_id"] for i in invoices
            ]

            selected_id = st.selectbox(
                "Select Invoice ID",
                invoice_ids,
                key="update_invoice_id"
            )

            record = get_invoice_by_id(selected_id)

            if record:
                with st.form("update_invoice_form"):

                    labour_cost = st.number_input(
                        "Labour Cost",
                        min_value=0.0,
                        value=float(record["labour_cost"])
                    )

                    parts_cost = st.number_input(
                        "Parts Cost",
                        min_value=0.0,
                        value=float(record["parts_cost"])
                    )

                    other_charges = st.number_input(
                        "Other Charges",
                        min_value=0.0,
                        value=float(record["other_charges"])
                    )

                    tax_amount = st.number_input(
                        "Tax Amount",
                        min_value=0.0,
                        value=float(record["tax_amount"])
                    )

                    discount = st.number_input(
                        "Discount",
                        min_value=0.0,
                        value=float(record["discount"])
                    )

                    due_date = st.date_input(
                        "Due Date",
                        value=record["due_date"]
                    )

                    notes = st.text_area(
                        "Notes",
                        value=record["notes"] or ""
                    )

                    submitted = st.form_submit_button(
                        "Update Invoice"
                    )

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
                                notes=notes or None
                            )

                            st.success(
                                "Invoice updated successfully!"
                            )
                            st.rerun()

                        except Exception as e:
                            st.error(str(e))

        else:
            st.info("No invoices available.")

    # DELETE INVOICE
    with tab4:
        st.subheader("Delete Invoice")

        invoices = get_all_invoices()

        if invoices:
            invoice_ids = [
                i["invoice_id"] for i in invoices
            ]

            delete_id = st.selectbox(
                "Select Invoice ID",
                invoice_ids,
                key="delete_invoice_id"
            )

            confirm = st.checkbox(
                "Confirm invoice deletion"
            )

            if st.button(
                "Delete Invoice",
                disabled=not confirm
            ):
                try:
                    result = delete_invoice(delete_id)

                    if result:
                        st.success(
                            "Invoice deleted successfully!"
                        )
                        st.rerun()
                    else:
                        st.error("Invoice not found.")

                except Exception as e:
                    st.error(str(e))

        else:
            st.info("No invoices available.")
elif page == "Reports":
    st.title("📊 Reports & Analytics")
    st.write("View service centre performance and business reports")

    # DASHBOARD SUMMARY
    st.subheader("Dashboard Overview")

    try:
        summary = get_dashboard_summary()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Customers", summary["total_customers"])
        col2.metric("Vehicles", summary["total_vehicles"])
        col3.metric("Mechanics", summary["total_mechanics"])
        col4.metric("Total Jobs", summary["total_jobs"])

        col5, col6, col7, col8 = st.columns(4)

        col5.metric("Spare Parts", summary["total_parts"])
        col6.metric("Invoices", summary["total_invoices"])
        col7.metric("Revenue", f"₹{summary['total_revenue']}")
        col8.metric("Low Stock Parts", summary["low_stock_parts"])

    except Exception as e:
        st.error(f"Dashboard error: {e}")

    st.divider()

    # REPORT TABS
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Job Status",
        "Revenue",
        "Mechanic Performance",
        "Inventory",
        "Popular Services",
        "Customers",
        "Monthly Revenue"
    ])

    # JOB STATUS REPORT
    with tab1:
        st.subheader("Job Status Report")

        try:
            job_report = get_job_status_report()

            if job_report:
                st.dataframe(
                    job_report,
                    width="stretch"
                )

                chart_data = {
                    str(row["job_status"]): int(row["total_jobs"] or 0)
                    for row in job_report
                }

                st.bar_chart(chart_data)

            else:
                st.info("No job records found.")

        except Exception as e:
            st.error(str(e))

    # REVENUE REPORT
    with tab2:
        st.subheader("Revenue Report")

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                key="revenue_start_date"
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                key="revenue_end_date"
            )

        if st.button("Generate Revenue Report"):
            try:
                revenue = get_revenue_report(
                    start_date,
                    end_date
                )

                if revenue:
                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Total Revenue",
                        f"₹{revenue['total_revenue']}"
                    )

                    col2.metric(
                        "Transactions",
                        revenue["total_transactions"]
                    )

                    col3.metric(
                        "Invoices Paid",
                        revenue["invoices_paid"]
                    )

                else:
                    st.info("No revenue records found.")

            except Exception as e:
                st.error(str(e))

    # MECHANIC PERFORMANCE REPORT
    with tab3:
        st.subheader("Mechanic Performance")

        try:
            mechanic_report = get_mechanic_performance_report()

            if mechanic_report:
                st.dataframe(
                    mechanic_report,
                    width="stretch"
                )

                st.bar_chart({
                    str(row["mechanic_name"] or f"Mechanic {row['mechanic_id']}"): int(row["completed_jobs"] or 0)
                    for row in mechanic_report
                })

            else:
                st.info("No mechanic records found.")

        except Exception as e:
            st.error(str(e))

    # INVENTORY REPORT
    with tab4:
        st.subheader("Inventory Report")

        try:
            inventory_report = get_inventory_report()

            if inventory_report:
                st.dataframe(
                    inventory_report,
                    width="stretch"
                )

                low_stock = [
                    item for item in inventory_report
                    if item["stock_status"] in [
                        "LOW_STOCK", "OUT_OF_STOCK"
                    ]
                ]

                st.subheader("Low Stock Items")

                if low_stock:
                    st.dataframe(
                        low_stock,
                        width="stretch"
                    )
                else:
                    st.success("All parts have sufficient stock.")

            else:
                st.info("No inventory records found.")

        except Exception as e:
            st.error(str(e))

    # POPULAR SERVICES REPORT
    with tab5:
        st.subheader("Popular Services")

        try:
            services = get_popular_services_report()

            if services:
                st.dataframe(
                    services,
                    width="stretch"
                )

                st.bar_chart({
                    str(row["service_type"] or "Unspecified"): int(row["total_jobs"] or 0)
                    for row in services
                })

            else:
                st.info("No service records found.")

        except Exception as e:
            st.error(str(e))

    # CUSTOMER REPORT
    with tab6:
        st.subheader("Customer Report")

        try:
            customers = get_customer_report()

            if customers:
                st.dataframe(
                    customers,
                    width="stretch"
                )

            else:
                st.info("No customer records found.")

        except Exception as e:
            st.error(str(e))

    # MONTHLY REVENUE REPORT
    with tab7:
        st.subheader("Monthly Revenue Analysis")

        try:
            monthly_report = get_monthly_revenue_report()

            if monthly_report:
                st.dataframe(
                    monthly_report,
                    width="stretch"
                )

                st.line_chart({
                    str(row["revenue_month"]): float(row["total_revenue"] or 0)
                    for row in monthly_report
                })

            else:
                st.info("No monthly revenue records found.")

        except Exception as e:
            st.error(str(e))

elif page == "Users":
    render_users_page(current_user)
