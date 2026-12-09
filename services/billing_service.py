
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from psycopg2.extras import RealDictCursor

from database.db_connection import get_connection


VALID_PAYMENT_METHODS = {
    "CASH",
    "UPI",
    "CARD",
    "BANK_TRANSFER",
    "OTHER"
}

VALID_PAYMENT_STATUSES = {
    "SUCCESS",
    "PENDING",
    "FAILED",
    "REFUNDED"
}


# -----------------------------
# VALIDATION HELPERS
# -----------------------------

def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}")


def validate_money(value, field_name="amount"):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"Invalid {field_name}")

    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{field_name} cannot be negative")

    return amount.quantize(Decimal("0.01"))


def get_db_connection():
    conn = get_connection()

    if conn is None:
        raise RuntimeError("Could not connect to database")

    return conn


# -----------------------------
# INVOICE STATUS CALCULATION
# -----------------------------

def _recalculate_invoice_status(cursor, invoice_id):
    cursor.execute("""
        SELECT grand_total
        FROM invoices
        WHERE invoice_id = %s
        FOR UPDATE;
    """, (invoice_id,))

    invoice = cursor.fetchone()

    if invoice is None:
        raise ValueError("Invoice not found")

    grand_total = invoice[0] or Decimal("0")

    cursor.execute("""
        SELECT
            COALESCE(SUM(amount) FILTER (
                WHERE payment_status = 'SUCCESS'
            ), 0),
            COALESCE(SUM(amount) FILTER (
                WHERE payment_status = 'REFUNDED'
            ), 0)
        FROM payments
        WHERE invoice_id = %s;
    """, (invoice_id,))

    successful_total, refunded_total = cursor.fetchone()

    if grand_total == 0:
        new_status = "PAID"
    elif refunded_total >= grand_total and refunded_total > 0:
        new_status = "REFUNDED"
    elif successful_total >= grand_total:
        new_status = "PAID"
    elif successful_total > 0:
        new_status = "PARTIALLY_PAID"
    else:
        new_status = "UNPAID"

    cursor.execute("""
        UPDATE invoices
        SET payment_status = %s
        WHERE invoice_id = %s;
    """, (new_status, invoice_id))

    return new_status


# -----------------------------
# 1. CREATE INVOICE
# -----------------------------

def create_invoice(
    job_id,
    labour_cost=0,
    parts_cost=0,
    other_charges=0,
    tax_amount=0,
    discount=0,
    due_date=None,
    notes=None
):
    validate_id(job_id, "job ID")

    labour = validate_money(labour_cost, "labour cost")
    parts = validate_money(parts_cost, "parts cost")
    other = validate_money(other_charges, "other charges")
    tax = validate_money(tax_amount, "tax amount")
    discount_value = validate_money(discount, "discount")

    grand_total = (
        labour + parts + other + tax - discount_value
    )

    if grand_total < 0:
        raise ValueError("Discount cannot exceed the total charges")

    invoice_number = "INV-" + uuid4().hex[:10].upper()

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO invoices (
                        job_id,
                        invoice_number,
                        labour_cost,
                        parts_cost,
                        other_charges,
                        tax_amount,
                        discount,
                        grand_total,
                        payment_status,
                        due_date,
                        notes
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, 'UNPAID', %s, %s
                    )
                    RETURNING invoice_id;
                """, (
                    job_id,
                    invoice_number,
                    labour,
                    parts,
                    other,
                    tax,
                    discount_value,
                    grand_total,
                    due_date,
                    notes
                ))

                invoice_id = cursor.fetchone()[0]

        return invoice_id

    finally:
        conn.close()


# -----------------------------
# 2. GET ALL INVOICES
# -----------------------------

def get_all_invoices():
    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM invoices
                ORDER BY invoice_id DESC;
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# -----------------------------
# 3. GET INVOICE BY ID
# -----------------------------

def get_invoice_by_id(invoice_id):
    validate_id(invoice_id, "invoice ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM invoices
                WHERE invoice_id = %s;
            """, (invoice_id,))

            return cursor.fetchone()

    finally:
        conn.close()


# -----------------------------
# 4. GET INVOICE BY JOB ID
# -----------------------------

def get_invoice_by_job(job_id):
    validate_id(job_id, "job ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM invoices
                WHERE job_id = %s;
            """, (job_id,))

            return cursor.fetchone()

    finally:
        conn.close()


# -----------------------------
# 5. UPDATE INVOICE
# -----------------------------

def update_invoice(
    invoice_id,
    labour_cost,
    parts_cost,
    other_charges,
    tax_amount,
    discount=0,
    due_date=None,
    notes=None
):
    validate_id(invoice_id, "invoice ID")

    labour = validate_money(labour_cost, "labour cost")
    parts = validate_money(parts_cost, "parts cost")
    other = validate_money(other_charges, "other charges")
    tax = validate_money(tax_amount, "tax amount")
    discount_value = validate_money(discount, "discount")

    grand_total = (
        labour + parts + other + tax - discount_value
    )

    if grand_total < 0:
        raise ValueError("Discount cannot exceed the total charges")

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE invoices
                    SET
                        labour_cost = %s,
                        parts_cost = %s,
                        other_charges = %s,
                        tax_amount = %s,
                        discount = %s,
                        grand_total = %s,
                        due_date = %s,
                        notes = %s
                    WHERE invoice_id = %s;
                """, (
                    labour,
                    parts,
                    other,
                    tax,
                    discount_value,
                    grand_total,
                    due_date,
                    notes,
                    invoice_id
                ))

                if cursor.rowcount == 0:
                    raise ValueError("Invoice not found")

                _recalculate_invoice_status(cursor, invoice_id)

        return True

    finally:
        conn.close()


# -----------------------------
# 6. UPDATE PAYMENT STATUS
# -----------------------------

def update_payment_status(payment_id, new_status):
    validate_id(payment_id, "payment ID")

    new_status = new_status.strip().upper()

    if new_status not in VALID_PAYMENT_STATUSES:
        raise ValueError("Invalid payment status")

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT invoice_id
                    FROM payments
                    WHERE payment_id = %s
                    FOR UPDATE;
                """, (payment_id,))

                payment = cursor.fetchone()

                if payment is None:
                    raise ValueError("Payment not found")

                invoice_id = payment[0]

                cursor.execute("""
                    UPDATE payments
                    SET payment_status = %s
                    WHERE payment_id = %s;
                """, (new_status, payment_id))

                invoice_status = _recalculate_invoice_status(
                    cursor, invoice_id
                )

        return invoice_status

    finally:
        conn.close()


# -----------------------------
# 7. DELETE INVOICE
# -----------------------------

def delete_invoice(invoice_id):
    validate_id(invoice_id, "invoice ID")

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM invoices
                    WHERE invoice_id = %s;
                """, (invoice_id,))

                return cursor.rowcount > 0

    finally:
        conn.close()


# -----------------------------
# 8. RECORD PAYMENT
# -----------------------------

def record_payment(
    invoice_id,
    amount,
    payment_method,
    transaction_reference=None,
    received_by=None,
    remarks=None
):
    validate_id(invoice_id, "invoice ID")

    payment_amount = validate_money(amount, "payment amount")

    if payment_amount <= 0:
        raise ValueError("Payment amount must be greater than zero")

    payment_method = payment_method.strip().upper()

    if payment_method not in VALID_PAYMENT_METHODS:
        raise ValueError("Invalid payment method")

    if received_by is not None:
        validate_id(received_by, "received by user ID")

    conn = get_db_connection()

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT invoice_id
                    FROM invoices
                    WHERE invoice_id = %s
                    FOR UPDATE;
                """, (invoice_id,))

                if cursor.fetchone() is None:
                    raise ValueError("Invoice not found")

                cursor.execute("""
                    INSERT INTO payments (
                        invoice_id,
                        amount,
                        payment_method,
                        transaction_reference,
                        payment_status,
                        received_by,
                        remarks
                    )
                    VALUES (%s, %s, %s, %s, 'SUCCESS', %s, %s)
                    RETURNING payment_id;
                """, (
                    invoice_id,
                    payment_amount,
                    payment_method,
                    transaction_reference,
                    received_by,
                    remarks
                ))

                payment_id = cursor.fetchone()[0]

                _recalculate_invoice_status(cursor, invoice_id)

        return payment_id

    finally:
        conn.close()


# -----------------------------
# 9. GET PAYMENTS BY INVOICE
# -----------------------------

def get_payments_by_invoice(invoice_id):
    validate_id(invoice_id, "invoice ID")

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM payments
                WHERE invoice_id = %s
                ORDER BY payment_id DESC;
            """, (invoice_id,))

            return cursor.fetchall()

    finally:
        conn.close()


# -----------------------------
# 10. GET ALL PAYMENTS
# -----------------------------

def get_all_payments():
    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM payments
                ORDER BY payment_id DESC;
            """)

            return cursor.fetchall()

    finally:
        conn.close()
