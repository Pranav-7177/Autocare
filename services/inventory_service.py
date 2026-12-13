
from decimal import Decimal, InvalidOperation

from psycopg2.extras import RealDictCursor
from database.db_connection import get_connection


VALID_MOVEMENT_TYPES = {"IN", "OUT", "ADJUSTMENT"}


def validate_id(value, field_name):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"Invalid {field_name}")


def validate_quantity(value, field_name="quantity"):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{field_name} must be a non-negative integer")

    return value


def validate_price(value):
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Invalid unit price")

    if not price.is_finite() or price < 0:
        raise ValueError("Unit price cannot be negative or invalid")

    return price


# 1. ADD NEW PART
def add_part(
    part_name,
    part_code,
    unit_price,
    category=None,
    description=None,
    stock_quantity=0,
    minimum_stock=0,
    supplier_name=None
):
    if not isinstance(part_name, str) or not part_name.strip():
        raise ValueError("Part name is required")

    if not isinstance(part_code, str) or not part_code.strip():
        raise ValueError("Part code is required")

    unit_price = validate_price(unit_price)
    stock_quantity = validate_quantity(stock_quantity, "stock_quantity")
    minimum_stock = validate_quantity(minimum_stock, "minimum_stock")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO parts (
                        part_name,
                        part_code,
                        category,
                        description,
                        unit_price,
                        stock_quantity,
                        minimum_stock,
                        supplier_name,
                        updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                    RETURNING part_id;
                """, (
                    part_name.strip(),
                    part_code.strip(),
                    category,
                    description,
                    unit_price,
                    stock_quantity,
                    minimum_stock,
                    supplier_name
                ))

                part_id = cursor.fetchone()[0]

                # Record initial stock as an incoming movement.
                if stock_quantity > 0:
                    cursor.execute("""
                        INSERT INTO stock_movements (
                            part_id,
                            movement_type,
                            quantity,
                            reference_type,
                            remarks,
                            movement_date
                        )
                        VALUES (%s, 'IN', %s, 'INITIAL_STOCK',
                                'Initial stock entry', NOW());
                    """, (part_id, stock_quantity))

                return part_id
    finally:
        conn.close()


# 2. GET ALL PARTS
def get_all_parts():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM parts
                ORDER BY part_id DESC;
            """)

            return cursor.fetchall()
    finally:
        conn.close()


# 3. GET PART BY ID
def get_part_by_id(part_id):
    validate_id(part_id, "part_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM parts
                WHERE part_id = %s;
            """, (part_id,))

            return cursor.fetchone()
    finally:
        conn.close()


# 4. UPDATE PART DETAILS
def update_part(
    part_id,
    part_name,
    part_code,
    unit_price,
    category=None,
    description=None,
    minimum_stock=0,
    supplier_name=None
):
    validate_id(part_id, "part_id")

    if not isinstance(part_name, str) or not part_name.strip():
        raise ValueError("Part name is required")

    if not isinstance(part_code, str) or not part_code.strip():
        raise ValueError("Part code is required")

    unit_price = validate_price(unit_price)
    minimum_stock = validate_quantity(minimum_stock, "minimum_stock")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE parts
                    SET part_name = %s,
                        part_code = %s,
                        unit_price = %s,
                        category = %s,
                        description = %s,
                        minimum_stock = %s,
                        supplier_name = %s,
                        updated_at = NOW()
                    WHERE part_id = %s
                    RETURNING part_id;
                """, (
                    part_name.strip(),
                    part_code.strip(),
                    unit_price,
                    category,
                    description,
                    minimum_stock,
                    supplier_name,
                    part_id
                ))

                return cursor.fetchone() is not None
    finally:
        conn.close()


# 5. DELETE PART
def delete_part(part_id):
    validate_id(part_id, "part_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM parts
                    WHERE part_id = %s
                    RETURNING part_id;
                """, (part_id,))

                return cursor.fetchone() is not None
    finally:
        conn.close()


# 6. UPDATE STOCK QUANTITY
def update_stock_quantity(
    part_id,
    movement_type,
    quantity,
    remarks=None,
    performed_by=None
):
    validate_id(part_id, "part_id")
    quantity = validate_quantity(quantity)

    if quantity == 0:
        raise ValueError("Quantity must be greater than zero")

    if not isinstance(movement_type, str):
        raise ValueError("Invalid movement type")

    movement_type = movement_type.strip().upper()

    if movement_type not in VALID_MOVEMENT_TYPES:
        raise ValueError("Movement type must be IN, OUT or ADJUSTMENT")

    if performed_by is not None:
        validate_id(performed_by, "performed_by")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:

                # Lock the part row to prevent conflicting stock updates.
                cursor.execute("""
                    SELECT stock_quantity
                    FROM parts
                    WHERE part_id = %s
                    FOR UPDATE;
                """, (part_id,))

                part = cursor.fetchone()

                if part is None:
                    raise ValueError("Part not found")

                current_stock = part[0] or 0

                if movement_type == "IN":
                    new_stock = current_stock + quantity

                elif movement_type == "OUT":
                    if current_stock < quantity:
                        raise ValueError("Insufficient stock")

                    new_stock = current_stock - quantity

                else:
                    # ADJUSTMENT means setting stock to the
                    # physically counted quantity.
                    new_stock = quantity

                cursor.execute("""
                    UPDATE parts
                    SET stock_quantity = %s,
                        updated_at = NOW()
                    WHERE part_id = %s;
                """, (new_stock, part_id))

                cursor.execute("""
                    INSERT INTO stock_movements (
                        part_id,
                        movement_type,
                        quantity,
                        reference_type,
                        remarks,
                        movement_date,
                        performed_by
                    )
                    VALUES (%s, %s, %s, 'MANUAL', %s, NOW(), %s);
                """, (
                    part_id,
                    movement_type,
                    quantity,
                    remarks,
                    performed_by
                ))

                return new_stock
    finally:
        conn.close()


# 7. GET LOW STOCK PARTS
def get_low_stock_parts():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM parts
                WHERE COALESCE(stock_quantity, 0)
                      <= COALESCE(minimum_stock, 0)
                ORDER BY stock_quantity ASC;
            """)

            return cursor.fetchall()
    finally:
        conn.close()


# 8. RECORD SPARE PART USAGE FOR A JOB CARD
def add_part_to_job(job_id, part_id, quantity, remarks=None):
    """Record a spare part used on a job card; DB trigger deducts stock automatically."""
    validate_id(job_id, "job_id")
    validate_id(part_id, "part_id")
    quantity = validate_quantity(quantity, "quantity")
    if quantity == 0:
        raise ValueError("Quantity must be greater than zero")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT job_id FROM job_cards WHERE job_id = %s;",
                    (job_id,),
                )
                if cursor.fetchone() is None:
                    raise ValueError("Job card not found")

                cursor.execute(
                    """
                    SELECT unit_price, stock_quantity
                    FROM parts
                    WHERE part_id = %s
                    FOR UPDATE;
                    """,
                    (part_id,),
                )
                part = cursor.fetchone()
                if part is None:
                    raise ValueError("Part not found")

                unit_price, current_stock = part[0], part[1] or 0
                if current_stock < quantity:
                    raise ValueError(
                        f"Insufficient stock: available {current_stock}, requested {quantity}"
                    )

                total_price = (Decimal(str(unit_price)) * quantity).quantize(Decimal("0.01"))
                cursor.execute(
                    """
                    INSERT INTO parts_used (
                        job_id,
                        part_id,
                        quantity,
                        unit_price,
                        total_price,
                        remarks
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING usage_id;
                    """,
                    (
                        job_id,
                        part_id,
                        quantity,
                        unit_price,
                        total_price,
                        remarks.strip() if isinstance(remarks, str) and remarks.strip() else None,
                    ),
                )
                return cursor.fetchone()[0]
    finally:
        conn.close()


# 9. GET PARTS USED FOR A JOB CARD
def get_parts_used_by_job(job_id):
    """Retrieve spare parts used for a given job card."""
    validate_id(job_id, "job_id")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Database connection failed")

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT
                    pu.usage_id,
                    pu.job_id,
                    pu.part_id,
                    p.part_code,
                    p.part_name,
                    p.category,
                    pu.quantity,
                    pu.unit_price,
                    pu.total_price,
                    pu.used_at,
                    pu.remarks
                FROM parts_used pu
                JOIN parts p ON pu.part_id = p.part_id
                WHERE pu.job_id = %s
                ORDER BY pu.used_at DESC, pu.usage_id DESC;
                """,
                (job_id,),
            )
            return cursor.fetchall()
    finally:
        conn.close()
