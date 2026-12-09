
from services.inspection_service import (
    create_inspection,
    delete_inspection,
    get_inspection_by_id
)

try:
    # Create a temporary inspection
    inspection_id = create_inspection(
        job_id=1,
        inspected_by=1,
        engine_condition="Temporary test",
        remarks="Temporary deletion test"
    )

    print("Temporary inspection created:", inspection_id)

    # Delete the temporary inspection
    result = delete_inspection(inspection_id)
    print("Inspection deleted:", result)

    # Verify deletion
    check = get_inspection_by_id(inspection_id)

    if check is None:
        print("DELETE TEST PASSED!")
    else:
        print("DELETE TEST FAILED!")

except Exception as e:
    print("ERROR:", repr(e))
