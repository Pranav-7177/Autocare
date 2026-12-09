
from datetime import date, datetime
from psycopg2.extras import RealDictCursor

from database.db_connection import get_connection


# ---------------------------------------------------------
# DATABASE CONNECTION HELPER
# ---------------------------------------------------------

def get_db_connection():
    conn = get_connection()

    if conn is None:
        raise ConnectionError("Unable to connect to the database.")

    return conn


# ---------------------------------------------------------
# DATE VALIDATION
# ---------------------------------------------------------

def validate_date_range(start_date, end_date):

    if not isinstance(start_date, date) or isinstance(start_date, datetime):
        raise ValueError("start_date must be a valid date.")

    if not isinstance(end_date, date) or isinstance(end_date, datetime):
        raise ValueError("end_date must be a valid date.")

    if start_date > end_date:
        raise ValueError("start_date cannot be greater than end_date.")


# ---------------------------------------------------------
# 1. DASHBOARD SUMMARY
# ---------------------------------------------------------

def get_dashboard_summary():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    (SELECT COUNT(*) FROM customers)
                        AS total_customers,

                    (SELECT COUNT(*) FROM vehicles)
                        AS total_vehicles,

                    (SELECT COUNT(*) FROM mechanics)
                        AS total_mechanics,

                    (SELECT COUNT(*) FROM job_cards)
                        AS total_jobs,

                    (SELECT COUNT(*) FROM parts)
                        AS total_parts,

                    (SELECT COUNT(*) FROM invoices)
                        AS total_invoices,

                    COALESCE(
                        (
                            SELECT SUM(amount)
                            FROM payments
                            WHERE payment_status = 'SUCCESS'
                        ), 0
                    ) AS total_revenue,

                    (
                        SELECT COUNT(*)
                        FROM parts
                        WHERE stock_quantity <= minimum_stock
                    ) AS low_stock_parts;
            """)

            return cursor.fetchone()

    finally:
        conn.close()


# ---------------------------------------------------------
# 2. JOB STATUS REPORT
# ---------------------------------------------------------

def get_job_status_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    job_status,
                    COUNT(*) AS total_jobs

                FROM job_cards

                GROUP BY job_status

                ORDER BY job_status;
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------------------------------
# 3. REVENUE REPORT
# ---------------------------------------------------------

def get_revenue_report(start_date, end_date):

    validate_date_range(start_date, end_date)

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    COALESCE(SUM(p.amount), 0) AS total_revenue,

                    COUNT(p.payment_id) AS total_transactions,

                    COUNT(DISTINCT i.invoice_id) AS invoices_paid

                FROM payments p

                LEFT JOIN invoices i
                    ON p.invoice_id = i.invoice_id

                WHERE p.payment_status = 'SUCCESS'

                  AND p.payment_date >= %s

                  AND p.payment_date < (%s + INTERVAL '1 day');
            """, (start_date, end_date))

            return cursor.fetchone()

    finally:
        conn.close()


# ---------------------------------------------------------
# 4. MONTHLY REVENUE REPORT
# ---------------------------------------------------------

def get_monthly_revenue_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    TO_CHAR(
                        DATE_TRUNC('month', payment_date),
                        'YYYY-MM'
                    ) AS revenue_month,

                    SUM(amount) AS total_revenue,

                    COUNT(*) AS total_transactions

                FROM payments

                WHERE payment_status = 'SUCCESS'

                  AND payment_date IS NOT NULL

                GROUP BY DATE_TRUNC('month', payment_date)

                ORDER BY DATE_TRUNC('month', payment_date);
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------------------------------
# 5. MECHANIC PERFORMANCE REPORT
# ---------------------------------------------------------

def get_mechanic_performance_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    m.mechanic_id,

                    m.full_name AS mechanic_name,

                    COUNT(ja.assignment_id) AS total_assignments,

                    COUNT(
                        CASE
                            WHEN ja.assignment_status = 'COMPLETED'
                            THEN 1
                        END
                    ) AS completed_jobs,

                    COUNT(
                        CASE
                            WHEN ja.assignment_status = 'IN_PROGRESS'
                            THEN 1
                        END
                    ) AS in_progress_jobs,

                    COUNT(
                        CASE
                            WHEN ja.assignment_status = 'ASSIGNED'
                            THEN 1
                        END
                    ) AS pending_jobs

                FROM mechanics m

                LEFT JOIN job_assignments ja
                    ON m.mechanic_id = ja.mechanic_id

                GROUP BY
                    m.mechanic_id,
                    m.full_name

                ORDER BY completed_jobs DESC;
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------------------------------
# 6. INVENTORY REPORT
# ---------------------------------------------------------

def get_inventory_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    part_id,

                    part_name,

                    part_code,

                    category,

                    unit_price,

                    stock_quantity,

                    minimum_stock,

                    CASE
                        WHEN stock_quantity = 0
                            THEN 'OUT_OF_STOCK'

                        WHEN stock_quantity <= minimum_stock
                            THEN 'LOW_STOCK'

                        ELSE 'IN_STOCK'
                    END AS stock_status

                FROM parts

                ORDER BY part_name;
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------------------------------
# 7. POPULAR SERVICES REPORT
# ---------------------------------------------------------

def get_popular_services_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                SELECT
                    service_type,

                    COUNT(*) AS total_jobs

                FROM job_cards

                WHERE service_type IS NOT NULL

                GROUP BY service_type

                ORDER BY total_jobs DESC;
            """)

            return cursor.fetchall()

    finally:
        conn.close()


# ---------------------------------------------------------
# 8. CUSTOMER REPORT
# ---------------------------------------------------------

def get_customer_report():

    conn = get_db_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:

            cursor.execute("""
                WITH vehicle_summary AS (

                    SELECT
                        customer_id,
                        COUNT(*) AS total_vehicles

                    FROM vehicles

                    GROUP BY customer_id

                ),

                job_summary AS (

                    SELECT
                        v.customer_id,
                        COUNT(j.job_id) AS total_jobs

                    FROM vehicles v

                    LEFT JOIN job_cards j
                        ON v.vehicle_id = j.vehicle_id

                    GROUP BY v.customer_id

                ),

                payment_summary AS (

                    SELECT
                        v.customer_id,

                        COALESCE(SUM(p.amount), 0) AS total_spending

                    FROM vehicles v

                    JOIN job_cards j
                        ON v.vehicle_id = j.vehicle_id

                    JOIN invoices i
                        ON j.job_id = i.job_id

                    JOIN payments p
                        ON i.invoice_id = p.invoice_id

                    WHERE p.payment_status = 'SUCCESS'

                    GROUP BY v.customer_id

                )

                SELECT
                    c.customer_id,

                    c.full_name,

                    c.phone,

                    c.email,

                    COALESCE(vs.total_vehicles, 0)
                        AS total_vehicles,

                    COALESCE(js.total_jobs, 0)
                        AS total_jobs,

                    COALESCE(ps.total_spending, 0)
                        AS total_spending

                FROM customers c

                LEFT JOIN vehicle_summary vs
                    ON c.customer_id = vs.customer_id

                LEFT JOIN job_summary js
                    ON c.customer_id = js.customer_id

                LEFT JOIN payment_summary ps
                    ON c.customer_id = ps.customer_id

                ORDER BY c.full_name;
            """)

            return cursor.fetchall()

    finally:
        conn.close()
