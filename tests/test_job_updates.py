
from services.job_service import (
    update_job_status,
    update_job_card,
    get_job_by_id
)

try:
    # Test 1: Update job status
    result = update_job_status(1, "INSPECTION")
    print("Status updated successfully:", result)

    # Test 2: Update job details
    result = update_job_card(
        job_id=1,
        customer_complaint="Engine noise and vibration",
        service_type="GENERAL_SERVICE",
        odometer_reading=26000,
        notes="Vehicle inspection started"
    )
    print("Job details updated successfully:", result)

    # Test 3: Verify final record
    print("\nUPDATED JOB CARD:")
    print(get_job_by_id(1))

except Exception as e:
    print("ERROR:", repr(e))
