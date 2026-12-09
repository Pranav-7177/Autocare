from database.db_connection import get_connection

VALID_FUEL_TYPES = {
    "PETROL", "DIESEL", "CNG",
    "ELECTRIC", "HYBRID", "OTHER"
}
# TO VALIDATE VEHICLE

def validate_vehicle(registration_number, make, model, fuel_type):
    if not registration_number or not registration_number.strip():
        raise ValueError("Registration number is required.")
    if not make or not make.strip():
        raise ValueError("Vehicle make is required.")
    if not model or not model.strip():
        raise ValueError("Vehicle model is required.")
    if fuel_type and fuel_type.upper() not in VALID_FUEL_TYPES:
        raise ValueError("Invalid fuel type.")

    return (
        registration_number.strip().upper(),
        make.strip(),
        model.strip(),
        fuel_type.upper() if fuel_type else None
    )

# TO ADD VEHICLE

def add_vehicle(
    customer_id,
    registration_number,
    make,
    model,
    manufacturing_year=None,
    fuel_type=None,
    color=None,
    chassis_number=None
):
    """Register a vehicle for an existing customer."""

    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Invalid customer ID.")

    registration_number, make, model, fuel_type = validate_vehicle(
        registration_number, make, model, fuel_type
    )
    if manufacturing_year is not None:
        if not isinstance(manufacturing_year, int) or not 1886 <= manufacturing_year <= 2100:
            raise ValueError("Invalid manufacturing year.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO vehicles
                    (customer_id, registration_number, make, model,
                     manufacturing_year, fuel_type, color, chassis_number)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING vehicle_id;
                """, (
                    customer_id, registration_number, make, model,
                    manufacturing_year, fuel_type,
                    color.strip() if color else None,
                    chassis_number.strip() if chassis_number else None
                ))

                vehicle_id = cursor.fetchone()[0]

        return vehicle_id

    finally:
        conn.close()

#TO GET ALL VEHICLES

def get_all_vehicles():
    """Retrieve all registered vehicles."""

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT vehicle_id, customer_id, registration_number,
                       make, model, manufacturing_year,
                       fuel_type, color, chassis_number
                FROM vehicles
                ORDER BY vehicle_id;
            """)
            return cursor.fetchall()
    finally:
        conn.close()

#TO GET VEHILE BY VEHICLE ID

def get_vehicle_by_id(vehicle_id):
    """Retrieve a vehicle using its ID."""

    if not isinstance(vehicle_id, int) or vehicle_id <= 0:
        raise ValueError("Invalid vehicle ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT vehicle_id, customer_id, registration_number,
                       make, model, manufacturing_year,
                       fuel_type, color, chassis_number
                FROM vehicles
                WHERE vehicle_id = %s;
            """, (vehicle_id,))
            return cursor.fetchone()
    finally:
        conn.close()

# TO GET VEHICLE BY CUSTOMER ID

def get_vehicles_by_customer(customer_id):
    """Retrieve all vehicles belonging to one customer."""

    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Invalid customer ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT vehicle_id, customer_id, registration_number,
                       make, model, manufacturing_year,
                       fuel_type, color, chassis_number
                FROM vehicles
                WHERE customer_id = %s
                ORDER BY vehicle_id;
            """, (customer_id,))
            return cursor.fetchall()
    finally:
        conn.close()
# TO UPDATE VEHICLE DETAILS

def update_vehicle(
    vehicle_id,
    customer_id,
    registration_number,
    make,
    model,
    manufacturing_year=None,
    fuel_type=None,
    color=None,
    chassis_number=None
):
    """Update an existing vehicle."""
    if not isinstance(vehicle_id, int) or vehicle_id <= 0:
        raise ValueError("Invalid vehicle ID.")
    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Invalid customer ID.")
    registration_number, make, model, fuel_type = validate_vehicle(
        registration_number, make, model, fuel_type
    )
    if manufacturing_year is not None:
        if not isinstance(manufacturing_year, int) or not 1886 <= manufacturing_year <= 2100:
            raise ValueError("Invalid manufacturing year.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE vehicles
                    SET customer_id = %s,
                        registration_number = %s,
                        make = %s,
                        model = %s,
                        manufacturing_year = %s,
                        fuel_type = %s,
                        color = %s,
                        chassis_number = %s
                    WHERE vehicle_id = %s
                    RETURNING vehicle_id;
                """, (
                    customer_id, registration_number, make, model,
                    manufacturing_year, fuel_type,
                    color.strip() if color else None,
                    chassis_number.strip() if chassis_number else None,
                    vehicle_id
                ))
                print("DEBUG vehicle_id:", vehicle_id)
                updated = cursor.fetchone()
                if updated is None:
                    raise ValueError("Vehicle not found.")
        return updated[0]
    finally:
        conn.close()

# TO DELETE VEHICLE

def delete_vehicle(vehicle_id):
    """Delete a vehicle if it is not referenced by a job card."""

    if not isinstance(vehicle_id, int) or vehicle_id <= 0:
        raise ValueError("Invalid vehicle ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM vehicles
                    WHERE vehicle_id = %s
                    RETURNING vehicle_id;
                """, (vehicle_id,))
                deleted = cursor.fetchone()

                if deleted is None:
                    raise ValueError("Vehicle not found.")
        return deleted[0]
    finally:
        conn.close()