
import uuid
from decimal import Decimal, InvalidOperation

from psycopg2.extras import RealDictCursor
from database.db_connection import get_connection


VALID_ESTIMATE_STATUSES = {
    "DRAFT",
    "SENT",
    "APPROVED",
    "REJECTED",
    "REVISED"
}


def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}")


def validate_cost(value, field_name):
    try:
        cost = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Invalid {field_name}")

    if not cost.is_finite() or cost < 0:
        raise ValueError(f"{field_name} cannot be negative or invalid")

    return cost


def calculate_total(labour_cost, parts_cost, other_charges, tax_amount):
    return (
        labour_cost +
        parts_cost +
        other_charges +
        tax_amount
    )


# 1. CREATE REPAIR ESTIMATE
def create_repair_estimate(
    job_id,
    labour_cost=0,
    parts_cost=0,
    other_charges=0,
    tax_amount=0,
    valid_until=None,
    notes=None
):
    validate_id(job_id, "job_id")

    labour_cost = validate_cost(labour_cost, "labour_cost")
    parts_cost = validate_cost(parts_cost, "parts_cost")
    other_charges = validate_cost(other_charges, "other_charges")
    tax_amount = validate_cost(tax_amount, "tax_amount")

    total = calculate_total(
        labour_cost, parts_cost, other_charges, tax_amount
    )

    estimate_number = "EST-" + uuid.uuid4().hex[:10].upper()

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO repair_estimates (
                        job_id,
                        estimate_number,
                        labour_cost,
                        parts_cost,
                        other_charges,
                        tax_amount,
                        total_estimated_cost,
                        estimate_status,
                        prepared_at,
                        valid_until,
                        notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s,
                            'DRAFT', NOW(), %s, %s)
                    RETURNING estimate_id;
                """, (
                    job_id,
                    estimate_number,
                    labour_cost,
                    parts_cost,
                    other_charges,
                    tax_amount,
                    total,
                    valid_until,
                    notes
                ))

                return cursor.fetchone()[0]
    finally:
        conn.close()


# 2. GET ALL ESTIMATES
def get_all_estimates():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM repair_estimates
                ORDER BY estimate_id DESC;
            """)
            return cursor.fetchall()
    finally:
        conn.close()


# 3. GET ESTIMATE BY ID
def get_estimate_by_id(estimate_id):
    validate_id(estimate_id, "estimate_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM repair_estimates
                WHERE estimate_id = %s;
            """, (estimate_id,))

            return cursor.fetchone()
    finally:
        conn.close()


# 4. GET ESTIMATES BY JOB ID
def get_estimates_by_job(job_id):
    validate_id(job_id, "job_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM repair_estimates
                WHERE job_id = %s
                ORDER BY prepared_at DESC;
            """, (job_id,))

            return cursor.fetchall()
    finally:
        conn.close()


# 5. UPDATE ESTIMATE DETAILS
def update_repair_estimate(
    estimate_id,
    labour_cost,
    parts_cost,
    other_charges,
    tax_amount,
    valid_until=None,
    notes=None
):
    validate_id(estimate_id, "estimate_id")

    labour_cost = validate_cost(labour_cost, "labour_cost")
    parts_cost = validate_cost(parts_cost, "parts_cost")
    other_charges = validate_cost(other_charges, "other_charges")
    tax_amount = validate_cost(tax_amount, "tax_amount")

    total = calculate_total(
        labour_cost, parts_cost, other_charges, tax_amount
    )

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE repair_estimates
                    SET labour_cost = %s,
                        parts_cost = %s,
                        other_charges = %s,
                        tax_amount = %s,
                        total_estimated_cost = %s,
                        valid_until = %s,
                        notes = %s
                    WHERE estimate_id = %s
                    RETURNING estimate_id;
                """, (
                    labour_cost,
                    parts_cost,
                    other_charges,
                    tax_amount,
                    total,
                    valid_until,
                    notes,
                    estimate_id
                ))

                return cursor.fetchone() is not None
    finally:
        conn.close()


# 6. UPDATE ESTIMATE STATUS
def update_estimate_status(estimate_id, new_status):
    validate_id(estimate_id, "estimate_id")

    new_status = new_status.strip().upper()

    if new_status not in VALID_ESTIMATE_STATUSES:
        raise ValueError("Invalid estimate status")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE repair_estimates
                    SET estimate_status = %s
                    WHERE estimate_id = %s
                    RETURNING estimate_id;
                """, (new_status, estimate_id))

                return cursor.fetchone() is not None
    finally:
        conn.close()


# 7. DELETE ESTIMATE
def delete_repair_estimate(estimate_id):
    validate_id(estimate_id, "estimate_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM repair_estimates
                    WHERE estimate_id = %s
                    RETURNING estimate_id;
                """, (estimate_id,))

                return cursor.fetchone() is not None
    finally:
        conn.close()
