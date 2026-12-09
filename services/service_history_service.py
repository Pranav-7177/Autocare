
from psycopg2.extras import RealDictCursor
from database.db_connection import get_connection


def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}")


def get_db_connection():
    conn = get_connection()

    if conn is None:
        raise RuntimeError("Could not connect to database")

    return conn


# ---------------------------------
# 1. COMPLETE VEHICLE SERVICE HISTORY
# ---------------------------------

def get_vehicle_service_history(vehicle_id):
    validate_id(vehicle_id, "vehicle ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    v.vehicle_id,
                    v.registration_number,
                    v.make,
                    v.model,
                    v.manufacturing_year,
                    v.fuel_type,

                    c.customer_id,
                    c.full_name AS customer_name,
                    c.phone AS customer_phone,

                    j.job_id,
                    j.job_number,
                    j.customer_complaint,
                    j.service_type,
                    j.odometer_reading,
                    j.job_status,
                    j.check_in_date,
                    j.expected_delivery_date,
                    j.actual_delivery_date

                FROM vehicles v

                JOIN customers c
                    ON v.customer_id = c.customer_id

                LEFT JOIN job_cards j
                    ON v.vehicle_id = j.vehicle_id

                WHERE v.vehicle_id = %s

                ORDER BY j.check_in_date DESC NULLS LAST;
            """, (vehicle_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------
# 2. CUSTOMER SERVICE HISTORY
# ---------------------------------

def get_customer_service_history(customer_id):
    validate_id(customer_id, "customer ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    c.customer_id,
                    c.full_name AS customer_name,
                    c.phone,

                    v.vehicle_id,
                    v.registration_number,
                    v.make,
                    v.model,

                    j.job_id,
                    j.job_number,
                    j.service_type,
                    j.customer_complaint,
                    j.job_status,
                    j.check_in_date,
                    j.actual_delivery_date

                FROM customers c

                LEFT JOIN vehicles v
                    ON c.customer_id = v.customer_id

                LEFT JOIN job_cards j
                    ON v.vehicle_id = j.vehicle_id

                WHERE c.customer_id = %s

                ORDER BY j.check_in_date DESC NULLS LAST;
            """, (customer_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------
# 3. COMPLETE JOB SERVICE DETAILS
# ---------------------------------

def get_job_service_details(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    j.*,

                    v.registration_number,
                    v.make,
                    v.model,
                    v.fuel_type,

                    c.customer_id,
                    c.full_name AS customer_name,
                    c.phone AS customer_phone,
                    c.email AS customer_email

                FROM job_cards j

                JOIN vehicles v
                    ON j.vehicle_id = v.vehicle_id

                JOIN customers c
                    ON v.customer_id = c.customer_id

                WHERE j.job_id = %s;
            """, (job_id,))

            return cursor.fetchone()

    finally:
        conn.close()


# ---------------------------------
# 4. JOB INSPECTION HISTORY
# ---------------------------------

def get_job_inspection_history(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    i.*,
                    m.full_name AS inspector_name

                FROM inspections i

                LEFT JOIN mechanics m
                    ON i.inspected_by = m.mechanic_id

                WHERE i.job_id = %s

                ORDER BY i.inspection_date DESC NULLS LAST;
            """, (job_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------
# 5. JOB MECHANIC HISTORY
# ---------------------------------

def get_job_mechanic_history(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    ja.assignment_id,
                    ja.job_id,
                    ja.mechanic_id,
                    ja.assigned_at,
                    ja.started_at,
                    ja.completed_at,
                    ja.assignment_status,
                    ja.remarks,

                    m.full_name AS mechanic_name,
                    m.phone AS mechanic_phone,
                    m.specialization

                FROM job_assignments ja

                JOIN mechanics m
                    ON ja.mechanic_id = m.mechanic_id

                WHERE ja.job_id = %s

                ORDER BY ja.assigned_at DESC NULLS LAST;
            """, (job_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------
# 6. JOB PARTS HISTORY
# ---------------------------------

def get_job_parts_history(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    pu.usage_id,
                    pu.job_id,
                    pu.part_id,
                    pu.quantity,
                    pu.unit_price,
                    pu.total_price,
                    pu.used_at,
                    pu.remarks,

                    p.part_name,
                    p.part_code,
                    p.category

                FROM parts_used pu

                JOIN parts p
                    ON pu.part_id = p.part_id

                WHERE pu.job_id = %s

                ORDER BY pu.used_at DESC NULLS LAST;
            """, (job_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------
# 7. JOB BILLING HISTORY
# ---------------------------------

def get_job_billing_history(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    i.invoice_id,
                    i.invoice_number,
                    i.labour_cost,
                    i.parts_cost,
                    i.other_charges,
                    i.tax_amount,
                    i.discount,
                    i.grand_total,
                    i.payment_status,
                    i.invoice_date,
                    i.due_date,

                    p.payment_id,
                    p.amount AS payment_amount,
                    p.payment_method,
                    p.transaction_reference,
                    p.payment_date,
                    p.payment_status AS individual_payment_status

                FROM invoices i

                LEFT JOIN payments p
                    ON i.invoice_id = p.invoice_id

                WHERE i.job_id = %s

                ORDER BY p.payment_date DESC NULLS LAST;
            """, (job_id,))

            return cursor.fetchall()

    finally:
        conn.close()
