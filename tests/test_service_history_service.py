
from services.service_history_service import (
    get_vehicle_service_history,
    get_customer_service_history,
    get_job_service_details,
    get_job_inspection_history,
    get_job_mechanic_history,
    get_job_parts_history,
    get_job_billing_history
)


def test_service_history():

    print("\n--- TEST 1: VEHICLE SERVICE HISTORY ---")

    vehicle_history = get_vehicle_service_history(8)
    print("Vehicle history records:", len(vehicle_history))
    assert isinstance(vehicle_history, list)

    print("\n--- TEST 2: CUSTOMER SERVICE HISTORY ---")

    customer_history = get_customer_service_history(1)
    print("Customer history records:", len(customer_history))
    assert isinstance(customer_history, list)

    print("\n--- TEST 3: JOB SERVICE DETAILS ---")

    job_details = get_job_service_details(1)
    print("Job details:", job_details)
    assert job_details is not None
    assert job_details["job_id"] == 1

    print("\n--- TEST 4: JOB INSPECTION HISTORY ---")

    inspection_history = get_job_inspection_history(1)
    print("Inspection records:", len(inspection_history))
    assert isinstance(inspection_history, list)

    print("\n--- TEST 5: JOB MECHANIC HISTORY ---")

    mechanic_history = get_job_mechanic_history(1)
    print("Mechanic records:", len(mechanic_history))
    assert isinstance(mechanic_history, list)

    print("\n--- TEST 6: JOB PARTS HISTORY ---")

    parts_history = get_job_parts_history(1)
    print("Parts records:", len(parts_history))
    assert isinstance(parts_history, list)

    print("\n--- TEST 7: JOB BILLING HISTORY ---")

    billing_history = get_job_billing_history(1)
    print("Billing records:", len(billing_history))
    assert isinstance(billing_history, list)

    print("\nALL 7 SERVICE HISTORY TESTS PASSED!")


if __name__ == "__main__":
    test_service_history()
