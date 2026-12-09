
from decimal import Decimal, InvalidOperation

from psycopg2.extras import RealDictCursor
from database.db_connection import get_connection


VALID_DECISIONS = {"APPROVED", "REJECTED"}


def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}")


def validate_decision(decision):
    if not isinstance(decision, str):
        raise ValueError("Decision must be a string")

    decision = decision.strip().upper()

    if decision not in VALID_DECISIONS:
        raise ValueError("Decision must be APPROVED or REJECTED")

    return decision


def validate_amount(amount):
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid approved amount")

    if not amount.is_finite() or amount < 0:
        raise ValueError("Approved amount cannot be negative or invalid")

    return amount


# 1. CREATE CUSTOMER APPROVAL
def create_approval(
    estimate_id,
    decision,
    customer_remarks=None,
    approved_amount=None
):
    validate_id(estimate_id, "estimate_id")
    decision = validate_decision(decision)

    if decision == "APPROVED":
        if approved_amount is not None:
            approved_amount = validate_amount(approved_amount)
    else:
        approved_amount = None

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:

                # Check that the estimate exists.
                cursor.execute("""
                    SELECT total_estimated_cost
                    FROM repair_estimates
                    WHERE estimate_id = %s
                    FOR UPDATE;
                """, (estimate_id,))

                estimate = cursor.fetchone()

                if estimate is None:
                    raise ValueError("Repair estimate not found")

                # Use the estimate total if no approved amount is supplied.
                if decision == "APPROVED" and approved_amount is None:
                    approved_amount = estimate[0]

                cursor.execute("""
                    INSERT INTO approvals (
                        estimate_id,
                        decision,
                        customer_remarks,
                        approved_amount,
                        decision_date
                    )
                    VALUES (%s, %s, %s, %s, NOW())
                    RETURNING approval_id;
                """, (
                    estimate_id,
                    decision,
                    customer_remarks,
                    approved_amount
                ))

                approval_id = cursor.fetchone()[0]

                # Synchronize the estimate status.
                cursor.execute("""
                    UPDATE repair_estimates
                    SET estimate_status = %s
                    WHERE estimate_id = %s;
                """, (decision, estimate_id))

                return approval_id

    finally:
        conn.close()


# 2. GET ALL APPROVALS
def get_all_approvals():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM approvals
                ORDER BY approval_id DESC;
            """)

            return cursor.fetchall()
    finally:
        conn.close()


# 3. GET APPROVAL BY ID
def get_approval_by_id(approval_id):
    validate_id(approval_id, "approval_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM approvals
                WHERE approval_id = %s;
            """, (approval_id,))

            return cursor.fetchone()
    finally:
        conn.close()


# 4. GET APPROVALS BY ESTIMATE
def get_approvals_by_estimate(estimate_id):
    validate_id(estimate_id, "estimate_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM approvals
                WHERE estimate_id = %s
                ORDER BY decision_date DESC;
            """, (estimate_id,))

            return cursor.fetchall()
    finally:
        conn.close()


# 5. UPDATE APPROVAL
def update_approval(
    approval_id,
    decision,
    customer_remarks=None,
    approved_amount=None
):
    validate_id(approval_id, "approval_id")
    decision = validate_decision(decision)

    if decision == "APPROVED":
        if approved_amount is not None:
            approved_amount = validate_amount(approved_amount)
    else:
        approved_amount = None

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    SELECT estimate_id
                    FROM approvals
                    WHERE approval_id = %s
                    FOR UPDATE;
                """, (approval_id,))

                approval = cursor.fetchone()

                if approval is None:
                    return False

                estimate_id = approval[0]

                cursor.execute("""
                    SELECT total_estimated_cost
                    FROM repair_estimates
                    WHERE estimate_id = %s
                    FOR UPDATE;
                """, (estimate_id,))

                estimate = cursor.fetchone()

                if estimate is None:
                    raise ValueError("Related estimate not found")

                if decision == "APPROVED" and approved_amount is None:
                    approved_amount = estimate[0]

                cursor.execute("""
                    UPDATE approvals
                    SET decision = %s,
                        customer_remarks = %s,
                        approved_amount = %s,
                        decision_date = NOW()
                    WHERE approval_id = %s;
                """, (
                    decision,
                    customer_remarks,
                    approved_amount,
                    approval_id
                ))

                cursor.execute("""
                    UPDATE repair_estimates
                    SET estimate_status = %s
                    WHERE estimate_id = %s;
                """, (decision, estimate_id))

                return True

    finally:
        conn.close()


# 6. DELETE APPROVAL
def delete_approval(approval_id):
    validate_id(approval_id, "approval_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM approvals
                    WHERE approval_id = %s
                    RETURNING approval_id;
                """, (approval_id,))

                return cursor.fetchone() is not None
    finally:
        conn.close()
