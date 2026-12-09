
from services.mechanic_assignment_service import (
    create_assignment,
    delete_assignment,
    get_assignment_by_id
)

try:
    # Create temporary assignment
    assignment_id = create_assignment(
        job_id=1,
        mechanic_id=1,
        remarks="Temporary deletion test"
    )

    print("TEMPORARY ASSIGNMENT CREATED:", assignment_id)

    # Delete temporary assignment
    result = delete_assignment(assignment_id)

    print("ASSIGNMENT DELETED:", result)

    # Verify deletion
    check = get_assignment_by_id(assignment_id)

    if check is None:
        print("DELETE TEST PASSED!")
    else:
        print("DELETE TEST FAILED!")

except Exception as e:
    print("DELETE TEST ERROR:", repr(e))
