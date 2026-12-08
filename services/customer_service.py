import re

# THIS IS TO ADD CUSTOMERS

from database.db_connection import get_connection
def add_customer(full_name, phone, email=None, address=None, city=None):
    """
    Add a new customer to the AutoCare database.

    Returns:
        customer_id of the newly created customer.
    """
    if not full_name or not full_name.strip():
        raise ValueError("Customer name is required.")

    if not phone:
        raise ValueError("Phone number is required.")

    phone = re.sub(r"[\s()-]", "", phone.strip())

    if not re.fullmatch(r"\+?[0-9]{7,15}", phone):
        raise ValueError("Enter a valid phone number.")

    if email:
        email = email.strip()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email address.")

    full_name = full_name.strip()
    address = address.strip() if address else None
    city = city.strip() if city else None
    email = email if email else None

    conn = get_connection()

    if conn is None:
        raise ConnectionError("Unable to connect to the database.")

    try:
        ##. Insert customer into database
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO customers
                    (full_name, phone, email, address, city)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING customer_id;
                """, (
                    full_name,
                    phone,
                    email,
                    address,
                    city
                ))
                customer_id = cursor.fetchone()[0]
        return customer_id
    finally:
        conn.close()

# FOR FETCHING ALL CUSTOOMER FROM THE DATABASE

def get_all_customers():
    """Fetch all customers from the database."""
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT customer_id, full_name, phone,
                       email, address, city, created_at
                FROM customers
                ORDER BY customer_id;
            """)
            customers = cursor.fetchall()
        return customers
    finally:
        conn.close()
        
# THIS IS TO GET CUSTOMER BY ID

def get_customer_by_id(customer_id):
    """Fetch one customer using their ID."""
    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Enter a valid customer ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to the database.")
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT customer_id, full_name, phone,
                       email, address, city, created_at
                FROM customers
                WHERE customer_id = %s;
            """, (customer_id,))
            customer = cursor.fetchone()
        return customer
    finally:
        conn.close()

# THIS IS TO UPDATE CUSTOMER DETAILS IN DATABASE

def update_customer(
    customer_id,
    full_name,
    phone,
    email=None,
    address=None,
    city=None
):
    """Update an existing customer's details."""
    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Invalid customer ID.")

    if not full_name or not full_name.strip():
        raise ValueError("Customer name is required.")

    if not phone:
        raise ValueError("Phone number is required.")
    phone = re.sub(r"[\s()-]", "", phone.strip())
    if not re.fullmatch(r"\+?[0-9]{7,15}", phone):
        raise ValueError("Enter a valid phone number.")

    if email:
        email = email.strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email.")

    full_name = full_name.strip()
    email = email or None
    address = address.strip() if address else None
    city = city.strip() if city else None

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    UPDATE customers
                    SET full_name = %s,
                        phone = %s,
                        email = %s,
                        address = %s,
                        city = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE customer_id = %s
                    RETURNING customer_id;
                """, (full_name,phone,email,address,city,customer_id
                ))
                updated = cursor.fetchone()
                if updated is None:
                    raise ValueError("Customer not found.")
        return updated[0]
    finally:
        conn.close()

# THIS IS TO DELETE CUSTOMER

def delete_customer(customer_id):
    """Delete a customer using their ID."""
    if not isinstance(customer_id, int) or customer_id <= 0:
        raise ValueError("Invalid customer ID.")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Unable to connect to database.")
    try:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM customers
                    WHERE customer_id = %s
                    RETURNING customer_id;
                """, (customer_id,))
                deleted = cursor.fetchone()
                if deleted is None:
                    raise ValueError("Customer not found.")
        return deleted[0]
    finally:
        conn.close()