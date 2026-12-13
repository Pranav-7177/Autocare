"""Vehicle Management page with Pandas search/sort, profile details, and service history."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_success, show_warning
from frontend.components.tables import render_searchable_table, render_table
from frontend.config import FUEL_TYPES
from frontend.utils.helpers import format_null, records_to_dataframe
from frontend.utils.session import invalidate_dashboard_cache
from services.service_history_service import get_vehicle_service_history
from services.vehicle_service import (
    add_vehicle,
    delete_vehicle,
    get_all_vehicles,
    get_vehicle_by_id,
    update_vehicle,
)

VEHICLE_COLUMNS = (
    "vehicle_id",
    "customer_id",
    "registration_number",
    "make",
    "model",
    "manufacturing_year",
    "fuel_type",
    "color",
    "chassis_number",
)


def render() -> None:
    """Render the Vehicle Management page."""
    render_page_header(
        "Vehicles",
        subtitle="Register customer vehicles and inspect vehicle service history.",
        breadcrumb="Navigation / Vehicles",
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "➕ Add Vehicle",
        "📋 View Vehicles",
        "✏️ Update Vehicle",
        "🗑️ Delete Vehicle",
    ])

    with tab1:
        st.subheader("Register New Vehicle")
        with st.form("add_vehicle_form"):
            customer_id = st.number_input("Customer ID", min_value=1, step=1)
            reg_no = st.text_input("Registration Number")
            make = st.text_input("Vehicle Make")
            model = st.text_input("Vehicle Model")
            year = st.number_input("Manufacturing Year", min_value=1886, max_value=2100, value=2024)
            fuel = st.selectbox("Fuel Type", FUEL_TYPES)
            color = st.text_input("Color")
            chassis = st.text_input("Chassis Number")

            submit = st.form_submit_button("Add Vehicle")
            if submit:
                try:
                    vehicle_id = add_vehicle(
                        int(customer_id), reg_no, make, model,
                        int(year), fuel, color, chassis,
                    )
                    invalidate_dashboard_cache()
                    show_success(f"Vehicle registered! ID: {vehicle_id}")
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Registered Vehicles")
        try:
            vehicles = get_all_vehicles()
            selected_fuel = st.selectbox("Filter by Fuel Type", ["ALL"] + FUEL_TYPES, key="vehicle_fuel_filter")
            fuel_filtered = (
                vehicles if selected_fuel == "ALL" else [v for v in vehicles if v[6] == selected_fuel]
            )
            df = records_to_dataframe(
                fuel_filtered,
                columns=VEHICLE_COLUMNS,
                labels={
                    "vehicle_id": "Vehicle ID",
                    "customer_id": "Customer ID",
                    "manufacturing_year": "Year",
                    "fuel_type": "Fuel",
                },
            )
            filtered = render_searchable_table(
                df,
                search_label="Search Vehicles (Registration, Make, Model, Fuel)",
                search_key="vehicle_table_search",
                empty_message="No vehicles registered yet.",
                sort_options=["Vehicle ID", "Registration Number", "Make", "Year"],
            )
            if not filtered.empty:
                show_success(f"Showing {len(filtered)} of {len(vehicles)} Vehicles")

            if vehicles:
                with st.expander("Vehicle Profile & Service History"):
                    vehicle_map = {v[0]: v for v in vehicles}
                    selected_vid = st.selectbox(
                        "Select Vehicle",
                        list(vehicle_map.keys()),
                        format_func=lambda vid: f"{vid} - {vehicle_map[vid][2]} ({vehicle_map[vid][3]} {vehicle_map[vid][4]})",
                        key="vehicle_profile_select",
                    )
                    detail = get_vehicle_by_id(int(selected_vid))
                    if detail:
                        render_detail_card(
                            f"Vehicle #{detail[0]} — {format_null(detail[2])}",
                            [
                                ("Vehicle ID", detail[0]),
                                ("Customer ID", detail[1]),
                                ("Registration Number", detail[2]),
                                ("Make & Model", f"{format_null(detail[3])} {format_null(detail[4])}"),
                                ("Manufacturing Year", detail[5]),
                                ("Fuel Type", detail[6]),
                                ("Color", detail[7]),
                                ("Chassis Number", detail[8]),
                            ],
                        )
                        history_rows = get_vehicle_service_history(int(selected_vid))
                        history_df = records_to_dataframe(
                            history_rows,
                            date_fields=("expected_delivery_date",),
                            datetime_fields=("check_in_date", "actual_delivery_date"),
                            status_fields=("job_status",),
                        )
                        st.markdown("**Service History for Selected Vehicle**")
                        render_table(history_df, empty_message="No service records for this vehicle yet.")
        except Exception as exc:
            show_error(str(exc))

    with tab3:
        st.subheader("Update Vehicle Details")
        vehicle_id = st.number_input("Vehicle ID", min_value=1, step=1, key="update_vehicle_id")

        if st.button("Find Vehicle"):
            try:
                vehicle = get_vehicle_by_id(int(vehicle_id))
                if vehicle:
                    st.session_state["edit_vehicle"] = vehicle
                else:
                    show_warning("Vehicle not found.")
            except Exception as exc:
                show_error(str(exc))

        vehicle = st.session_state.get("edit_vehicle")
        if vehicle and vehicle[0] == vehicle_id:
            with st.form("update_vehicle_form"):
                customer_id = st.number_input("Customer ID", min_value=1, value=int(vehicle[1]))
                reg_no = st.text_input("Registration Number", value=vehicle[2] or "")
                make = st.text_input("Make", value=vehicle[3] or "")
                model = st.text_input("Model", value=vehicle[4] or "")
                year = st.number_input(
                    "Manufacturing Year",
                    min_value=1886,
                    max_value=2100,
                    value=int(vehicle[5] or 2024),
                )
                current_fuel = vehicle[6] or "OTHER"
                fuel = st.selectbox("Fuel Type", FUEL_TYPES, index=FUEL_TYPES.index(current_fuel))
                color = st.text_input("Color", value=vehicle[7] or "")
                chassis = st.text_input("Chassis Number", value=vehicle[8] or "")

                save = st.form_submit_button("Save Changes")
                if save:
                    try:
                        update_vehicle(
                            int(vehicle_id), int(customer_id),
                            reg_no, make, model, int(year),
                            fuel, color, chassis,
                        )
                        invalidate_dashboard_cache()
                        show_success("Vehicle updated successfully!")
                        st.session_state.pop("edit_vehicle", None)
                    except Exception as exc:
                        show_error(str(exc))

    with tab4:
        st.subheader("Delete Vehicle")
        delete_id = st.number_input("Vehicle ID to Delete", min_value=1, step=1, key="delete_vehicle_id")
        confirm = st.checkbox("Confirm vehicle deletion")

        if st.button("Delete Vehicle", type="primary"):
            if confirm:
                try:
                    deleted_id = delete_vehicle(int(delete_id))
                    invalidate_dashboard_cache()
                    show_success(f"Vehicle {deleted_id} deleted!")
                except Exception as exc:
                    show_error(str(exc))
            else:
                show_warning("Please confirm before deleting.")
