from database.db_connection import get_connection

def create_inspection(
    job_id,
    inspected_by=None,
    engine_condition=None,
    brake_condition=None,
    tyre_condition=None,
    battery_condition=None,
    oil_condition=None,
    electrical_condition=None,
    additional_findings=None,
    recommended_repairs=None,
    remarks=None
):
    """Create an inspection record for a job card."""
    if not isinstance(job_id, int) or job_id <= 0:
        raise ValueError("Invalid job ID.")

    conn = get_connection()

    if conn is None:
        raise ConnectionError("Unable to connect to the database.")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO inspections (
                        job_id,
                        inspected_by,
                        engine_condition,
                        brake_condition,
                        tyre_condition,
                        battery_condition,
                        oil_condition,
                        electrical_condition,
                        additional_findings,
                        recommended_repairs,
                        inspection_date,
                        remarks
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        CURRENT_TIMESTAMP, %s
                    )
                    RETURNING inspection_id;
                """, (
                    job_id,
                    inspected_by,
                    engine_condition,
                    brake_condition,
                    tyre_condition,
                    battery_condition,
                    oil_condition,
                    electrical_condition,
                    additional_findings,
                    recommended_repairs,
                    remarks
                ))
                result = cursor.fetchone()
        return result[0]
    finally:
        conn.close()

def get_all_inspections():
    """Retrieve all inspection records."""
    conn = get_connection()

    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM inspections
                ORDER BY inspection_id DESC;
            """)
            return cursor.fetchall()
    finally:
        conn.close()


def get_inspection_by_id(inspection_id):
    """Retrieve one inspection using its ID."""

    if not isinstance(inspection_id, int) or inspection_id <= 0:
        raise ValueError("Invalid inspection ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM inspections
                WHERE inspection_id = %s;
            """, (inspection_id,))
            return cursor.fetchone()
    finally:
        conn.close()

def get_inspections_by_job(job_id):
    """Retrieve all inspections belonging to a job card."""
    if not isinstance(job_id, int) or job_id <= 0:
        raise ValueError("Invalid job ID.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM inspections
                WHERE job_id = %s
                ORDER BY inspection_id DESC;
            """, (job_id,))

            return cursor.fetchall()

    finally:
        conn.close()

def update_inspection(
    inspection_id,
    engine_condition=None,
    brake_condition=None,
    tyre_condition=None,
    battery_condition=None,
    oil_condition=None,
    electrical_condition=None,
    additional_findings=None,
    recommended_repairs=None,
    remarks=None
):
    """Update an existing inspection."""
    if not isinstance(inspection_id, int) or inspection_id <= 0:
        raise ValueError("Invalid inspection ID.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE inspections
                    SET engine_condition = %s,
                        brake_condition = %s,
                        tyre_condition = %s,
                        battery_condition = %s,
                        oil_condition = %s,
                        electrical_condition = %s,
                        additional_findings = %s,
                        recommended_repairs = %s,
                        remarks = %s
                    WHERE inspection_id = %s
                    RETURNING inspection_id;
                """, (
                    engine_condition,
                    brake_condition,
                    tyre_condition,
                    battery_condition,
                    oil_condition,
                    electrical_condition,
                    additional_findings,
                    recommended_repairs,
                    remarks,
                    inspection_id
                ))

                result = cursor.fetchone()
                if result is None:
                    raise ValueError("Inspection not found.")
        return result[0]
    finally:
        conn.close()

def delete_inspection(inspection_id):
    """Delete an inspection record."""
    if not isinstance(inspection_id, int) or inspection_id <= 0:
        raise ValueError("Invalid inspection ID.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM inspections
                    WHERE inspection_id = %s
                    RETURNING inspection_id;
                """, (inspection_id,))
                result = cursor.fetchone()
                if result is None:
                    raise ValueError("Inspection not found.")
        return result[0]
    finally:
        conn.close()
