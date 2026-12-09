
from services.job_service import create_job_card

try:
    result = create_job_card(
        vehicle_id=8,
        created_by=1,
        customer_complaint="Engine making unusual noise",
        service_type="GENERAL_SERVICE",
        odometer_reading=25000,
        notes="AutoCare job card testing"
    )

    print("\nJOB CARD CREATED SUCCESSFULLY!")
    print("Generated Job ID:", result[0])
    print("Generated Job Number:", result[1])

except Exception as e:
    print("\nJOB CARD CREATION FAILED!")
    print("Error:", repr(e))
