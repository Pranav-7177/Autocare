from database.db_connection import get_connection

def validate_mechanic(full_name, phone, experience_years=None):
    if not full_name or not full_name.strip():
        raise ValueError("Mechanic name is required.")
    if not phone or not phone.strip():
        raise ValueError("Mechanic phone number is required.")
    full_name = full_name.strip()
    phone = phone.strip()
    if experience_years is not None:
        if isinstance(experience_years, bool) or not isinstance(experience_years, int):
            raise ValueError("Experience must be a whole number.")

        if experience_years < 0:
            raise ValueError("Experience cannot be negative.")

    return full_name, phone

#TO ADD MECHANIC
def add_mechanic(
    full_name,
    phone,
    user_id=None,
    specialization=None,
    experience_years=None,
    is_available=True,
    joining_date=None
):
    full_name, phone = validate_mechanic(
        full_name, phone, experience_years
    )
    if user_id is not None:
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("User ID must be a positive integer.")
    if not isinstance(is_available, bool):
        raise ValueError("Availability must be True or False.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO mechanics (
                        user_id, full_name, phone, specialization,
                        experience_years, is_available, joining_date
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING mechanic_id
                    """,
                    (
                        user_id,
                        full_name,
                        phone,
                        specialization.strip() if specialization else None,
                        experience_years,
                        is_available,
                        joining_date
                    )
                )
                return cur.fetchone()[0]
    finally:
        conn.close()

#TO GET ALL MECHANICS
def get_all_mechanics():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT mechanic_id, user_id, full_name, phone,
                       specialization, experience_years,
                       is_available, joining_date, created_at
                FROM mechanics
                ORDER BY mechanic_id
                """
            )
            return cur.fetchall()
    finally:
        conn.close()

#TO GET MECHANIC BY ID
def get_mechanic_by_id(mechanic_id):
    if isinstance(mechanic_id, bool) or not isinstance(mechanic_id, int) or mechanic_id <= 0:
        raise ValueError("Mechanic ID must be a positive integer.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT mechanic_id, user_id, full_name, phone,
                       specialization, experience_years,
                       is_available, joining_date, created_at
                FROM mechanics
                WHERE mechanic_id = %s
                """,
                (mechanic_id,)
            )
            return cur.fetchone()
    finally:
        conn.close()

#TO UPDATE MECHANIC
def update_mechanic(
    mechanic_id,
    full_name,
    phone,
    user_id=None,
    specialization=None,
    experience_years=None,
    is_available=True,
    joining_date=None
):
    if isinstance(mechanic_id, bool) or not isinstance(mechanic_id, int) or mechanic_id <= 0:
        raise ValueError("Mechanic ID must be a positive integer.")

    full_name, phone = validate_mechanic(
        full_name, phone, experience_years
    )

    if user_id is not None:
        if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("User ID must be a positive integer.")

    if not isinstance(is_available, bool):
        raise ValueError("Availability must be True or False.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE mechanics
                    SET user_id = %s,
                        full_name = %s,
                        phone = %s,
                        specialization = %s,
                        experience_years = %s,
                        is_available = %s,
                        joining_date = %s
                    WHERE mechanic_id = %s
                    RETURNING mechanic_id
                    """,
                    (
                        user_id,
                        full_name,
                        phone,
                        specialization.strip() if specialization else None,
                        experience_years,
                        is_available,
                        joining_date,
                        mechanic_id
                    )
                )

                result = cur.fetchone()
                if result is None:
                    raise ValueError("Mechanic not found.")
                return result[0]
    finally:
        conn.close()

#TO DELETER MECHANIC
def delete_mechanic(mechanic_id):
    if isinstance(mechanic_id, bool) or not isinstance(mechanic_id, int) or mechanic_id <= 0:
        raise ValueError("Mechanic ID must be a positive integer.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM mechanics
                    WHERE mechanic_id = %s
                    RETURNING mechanic_id
                    """,
                    (mechanic_id,)
                )
                result = cur.fetchone()
                if result is None:
                    raise ValueError("Mechanic not found.")
                return result[0]
    finally:
        conn.close()

#TO UPDATE MECHANIC AVALIABILITY
def update_mechanic_availability(mechanic_id, is_available):
    if isinstance(mechanic_id, bool) or not isinstance(mechanic_id, int) or mechanic_id <= 0:
        raise ValueError("Mechanic ID must be a positive integer.")

    if not isinstance(is_available, bool):
        raise ValueError("Availability must be True or False.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE mechanics
                    SET is_available = %s
                    WHERE mechanic_id = %s
                    RETURNING mechanic_id
                    """,
                    (is_available, mechanic_id)
                )
                result = cur.fetchone()
                if result is None:
                    raise ValueError("Mechanic not found.")
                return result[0]
    finally:
        conn.close()