"""Inspection Management page."""

import streamlit as st

from frontend.components.cards import render_detail_card
from frontend.components.navbar import render_page_header
from frontend.components.notifications import show_error, show_info, show_success
from frontend.components.tables import render_table
from frontend.utils.helpers import format_datetime, format_records
from frontend.utils.session import invalidate_dashboard_cache
from services.inspection_service import (
    create_inspection,
    delete_inspection,
    get_all_inspections,
    get_inspection_by_id,
    get_inspections_by_job,
    update_inspection,
)
from services.mechanic_service import get_all_mechanics

INSPECTION_COLUMNS = (
    "inspection_id",
    "job_id",
    "inspected_by",
    "engine_condition",
    "brake_condition",
    "tyre_condition",
    "battery_condition",
    "oil_condition",
    "electrical_condition",
    "additional_findings",
    "recommended_repairs",
    "inspection_date",
    "remarks",
)


def _format_inspections(rows):
    return format_records(
        rows,
        columns=INSPECTION_COLUMNS,
        labels={
            "inspection_id": "Inspection ID",
            "job_id": "Job ID",
            "inspected_by": "Mechanic ID",
        },
        datetime_fields=("inspection_date",),
    )


def render() -> None:
    """Render the Inspection Management page."""
    render_page_header(
        "Inspections",
        subtitle="Record and review vehicle inspection reports.",
        breadcrumb="Navigation / Inspections",
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Add Inspection",
        "View Inspections",
        "Update Inspection",
        "Delete Inspection",
    ])

    with tab1:
        st.subheader("Create New Inspection")
        mechanics = get_all_mechanics()
        mechanic_options = [None] + [m[0] for m in mechanics]
        mechanic_labels = {m[0]: f"{m[0]} - {m[2]}" for m in mechanics}

        with st.form("add_inspection_form"):
            job_id = st.number_input("Job ID", min_value=1, step=1)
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
                        remarks=remarks or None,
                    )
                    show_success(f"Inspection created! ID: {inspection_id}")
                    invalidate_dashboard_cache()
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))

    with tab2:
        st.subheader("All Inspection Records")
        inspections = get_all_inspections()
        if render_table(_format_inspections(inspections), empty_message="No inspections found."):
            with st.expander("Organized Inspection Report"):
                imap = {i[0]: i for i in inspections}
                selected_iid = st.selectbox(
                    "Select Inspection Report",
                    list(imap.keys()),
                    format_func=lambda iid: f"Inspection #{iid} (Job ID {imap[iid][1]})",
                    key="inspection_report_select",
                )
                rep = get_inspection_by_id(int(selected_iid))
                if rep:
                    render_detail_card(
                        f"Inspection Report #{rep[0]}",
                        [
                            ("Job ID", rep[1]),
                            ("Inspected By (Mechanic ID)", rep[2]),
                            ("Inspection Date", format_datetime(rep[11])),
                            ("Engine Condition", rep[3]),
                            ("Brake Condition", rep[4]),
                            ("Tyre Condition", rep[5]),
                            ("Battery Condition", rep[6]),
                            ("Oil Condition", rep[7]),
                            ("Electrical Condition", rep[8]),
                            ("Additional Findings", rep[9]),
                            ("Recommended Repairs", rep[10]),
                            ("Remarks", rep[12]),
                        ],
                    )

            search_job = st.number_input(
                "Search Inspections by Job ID",
                min_value=1,
                step=1,
                key="inspection_job_search",
            )
            if st.button("Search by Job ID"):
                try:
                    records = get_inspections_by_job(int(search_job))
                    render_table(_format_inspections(records), empty_message="No inspections found for this job.")
                except Exception as exc:
                    show_error(str(exc))

    with tab3:
        st.subheader("Update Inspection")
        inspections = get_all_inspections()
        if inspections:
            inspection_ids = [i[0] for i in inspections]
            selected_id = st.selectbox("Select Inspection ID", inspection_ids)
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

                    submitted = st.form_submit_button("Update Inspection")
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
                                remarks=remarks or None,
                            )
                            show_success("Inspection updated successfully!")
                            invalidate_dashboard_cache()
                            st.rerun()
                        except Exception as exc:
                            show_error(str(exc))
        else:
            show_info("No inspections available.")

    with tab4:
        st.subheader("Delete Inspection")
        inspections = get_all_inspections()
        if inspections:
            inspection_ids = [i[0] for i in inspections]
            delete_id = st.selectbox("Select Inspection ID", inspection_ids, key="delete_inspection")
            confirm = st.checkbox("Confirm deletion", key="confirm_inspection_delete")

            if st.button("Delete Inspection", disabled=not confirm):
                try:
                    delete_inspection(delete_id)
                    invalidate_dashboard_cache()
                    show_success("Inspection deleted successfully!")
                    st.rerun()
                except Exception as exc:
                    show_error(str(exc))
        else:
            show_info("No inspections available.")
