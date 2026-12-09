
from services.vehicle_service import (
    update_vehicle,
    get_vehicle_by_id
)

try:
    # Use the vehicle ID generated during registration
    vehicle_id = 8

    updated_id = update_vehicle(
        vehicle_id=vehicle_id,
        customer_id=6,
        registration_number="TS09XY9876",
chassis_number="TESTCHASSIS987654",
        make="Hyundai",
        model="i20 Sportz",
        manufacturing_year=2023,
        fuel_type="PETROL",
        color="Black"
    )

    print("Vehicle updated successfully!")
    print("Updated Vehicle ID:", updated_id)

    vehicle = get_vehicle_by_id(vehicle_id)

    print("\nUPDATED VEHICLE:")
    print(vehicle)

except Exception as e:
    print("ERROR:", repr(e))
