import uuid
from database.db_connection import get_connection
VALID_JOB_STATUSES = {
    "OPEN",
    "INSPECTION",
    "ESTIMATE_PENDING",
    "AWAITING_APPROVAL",
    "APPROVED",
    "WAITING_FOR_PARTS",
    "IN_PROGRESS",
    "COMPLETED",
    "CLOSED",
    "CANCELLED"
}

#TO CREATE JOB CARD
def create_job_card(
    vehicle_id,
    customer_complaint,
    service_type=None,
    odometer_reading=None,
    expected_delivery_date=None,
    created_by=None,
    notes=None
):
    """Create a new job card for a vehicle."""

    if not isinstance(vehicle_id, int) or vehicle_id <= 0:
        raise ValueError("Invalid vehicle ID.")
    if not customer_complaint or not customer_complaint.strip():
        raise ValueError("Customer complaint is required.")
    if odometer_reading is not None:
        if not isinstance(odometer_reading, int) or odometer_reading < 0:
            raise ValueError("Invalid odometer reading.")

    # Generate a unique job number
    job_number = "JC-" + uuid.uuid4().hex[:10].upper()
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO job_cards (
                        vehicle_id,
                        created_by,
                        job_number,
                        customer_complaint,
                        service_type,
                        odometer_reading,
                        job_status,
                        expected_delivery_date,
                        notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING job_id, job_number;
                """, (
                    vehicle_id,
                    created_by,
                    job_number,
                    customer_complaint.strip(),
                    service_type.strip() if service_type else None,
                    odometer_reading,
                    "OPEN",
                    expected_delivery_date,
                    notes.strip() if notes else None
                ))
                result = cursor.fetchone()
        return result
    finally:
        conn.close()

#TO RETRIVE ALL THE JOB CARDS
def get_all_job_cards():
    """Retrieve all job cards."""
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM job_cards
                ORDER BY job_id DESC;
            """)
            return cursor.fetchall()
    finally:
        conn.close()

#TO GET JOB BY ID
def get_job_by_id(job_id):
    """Retrieve a job card using its ID."""
    if not isinstance(job_id, int) or job_id <= 0:
        raise ValueError("Invalid job ID.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM job_cards
                WHERE job_id = %s;
            """, (job_id,))
            return cursor.fetchone()
    finally:
        conn.close()

#TO GET JOBS BY VEHICLE ID
def get_jobs_by_vehicle(vehicle_id):
    """Retrieve all job cards for a vehicle."""
    if not isinstance(vehicle_id, int) or vehicle_id <= 0:
        raise ValueError("Invalid vehicle ID.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM job_cards
                WHERE vehicle_id = %s
                ORDER BY job_id DESC;
            """, (vehicle_id,))
            return cursor.fetchall()
    finally:
        conn.close()

# THIS IS TO UPDATE JOB STATUS
def update_job_status(job_id, new_status):
    """Update the status of a job card."""

    if not isinstance(job_id, int) or job_id <= 0:
        raise ValueError("Invalid job ID.")
    new_status = new_status.strip().upper()
    if new_status not in VALID_JOB_STATUSES:
        raise ValueError("Invalid job status.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE job_cards
                    SET job_status = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE job_id = %s
                    RETURNING job_id;
                """, (new_status, job_id))

                result = cursor.fetchone()
                if result is None:
                    raise ValueError("Job card not found.")
        return result[0]
    finally:
        conn.close()

#TOUPDATE JOB CARD
def update_job_card(
    job_id,
    customer_complaint,
    service_type=None,
    odometer_reading=None,
    expected_delivery_date=None,
    notes=None
):
    """Update job card information."""

    if not isinstance(job_id, int) or job_id <= 0:
        raise ValueError("Invalid job ID.")
    if not customer_complaint or not customer_complaint.strip():
        raise ValueError("Customer complaint is required.")
    if odometer_reading is not None:
        if not isinstance(odometer_reading, int) or odometer_reading < 0:
            raise ValueError("Invalid odometer reading.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE job_cards
                    SET customer_complaint = %s,
                        service_type = %s,
                        odometer_reading = %s,
                        expected_delivery_date = %s,
                        notes = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE job_id = %s
                    RETURNING job_id;
                """, (
                    customer_complaint.strip(),
                    service_type.strip() if service_type else None,
                    odometer_reading,
                    expected_delivery_date,
                    notes.strip() if notes else None,
                    job_id
                ))
                result = cursor.fetchone()
                if result is None:
                    raise ValueError("Job card not found.")
        return result[0]
    finally:
        conn.close()
