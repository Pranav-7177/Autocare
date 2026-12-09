
from services.mechanic_service import (
    update_mechanic_availability,
    get_mechanic_by_id
)

try:
    mechanic_id = 1  # Replace with your actual mechanic ID

    # Mark mechanic unavailable
    result = update_mechanic_availability(
        mechanic_id,
        False
    )

    print("AVAILABILITY UPDATED:", result)
    print("MECHANIC DETAILS:")
    print(get_mechanic_by_id(mechanic_id))

    # Mark mechanic available again
    update_mechanic_availability(
        mechanic_id,
        True
    )

    print("\nAVAILABILITY RESTORED:")
    print(get_mechanic_by_id(mechanic_id))

except Exception as e:
    print("AVAILABILITY TEST FAILED:", repr(e))

from services.mechanic_service import (
    add_mechanic,
    delete_mechanic,
    get_mechanic_by_id
)

try:
    # Create temporary mechanic
    mechanic_id = add_mechanic(
        full_name="Temporary Mechanic",
        phone="9123456780",
        specialization="Testing",
        experience_years=1
    )

    print("TEMPORARY MECHANIC CREATED:", mechanic_id)

    # Delete temporary mechanic
    result = delete_mechanic(mechanic_id)
    print("MECHANIC DELETED:", result)

    # Verify deletion
    check = get_mechanic_by_id(mechanic_id)

    if check is None:
        print("DELETE TEST PASSED!")
    else:
        print("DELETE TEST FAILED!")

except Exception as e:
    print("DELETE TEST ERROR:", repr(e))
