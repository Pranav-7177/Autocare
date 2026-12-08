
import os
import hashlib
import secrets

from database.db_connection import get_connection


# Secure password hashing using Python's standard library
def hash_password(password):
    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        260000
    ).hex()

    return f"pbkdf2_sha256$260000${salt}${hashed}"


def get_or_create_customer(cursor, customer):
    cursor.execute(
        "SELECT customer_id FROM customers WHERE phone = %s LIMIT 1",
        (customer["phone"],)
    )

    result = cursor.fetchone()

    if result:
        return result[0]

    cursor.execute("""
        INSERT INTO customers
        (full_name, phone, email, address, city)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING customer_id
    """, (
        customer["full_name"],
        customer["phone"],
        customer["email"],
        customer["address"],
        customer["city"]
    ))

    return cursor.fetchone()[0]


def get_or_create_mechanic(cursor, mechanic):
    cursor.execute(
        "SELECT mechanic_id FROM mechanics WHERE phone = %s LIMIT 1",
        (mechanic["phone"],)
    )

    result = cursor.fetchone()

    if result:
        return result[0]

    cursor.execute("""
        INSERT INTO mechanics
        (full_name, phone, specialization, experience_years)
        VALUES (%s, %s, %s, %s)
        RETURNING mechanic_id
    """, (
        mechanic["full_name"],
        mechanic["phone"],
        mechanic["specialization"],
        mechanic["experience_years"]
    ))

    return cursor.fetchone()[0]


def seed_database():

    conn = get_connection()

    if conn is None:
        print("Could not connect to database.")
        return

    try:
        seed_password = os.getenv("AUTOCARE_SEED_PASSWORD")

        if not seed_password:
            raise ValueError(
                "Set AUTOCARE_SEED_PASSWORD before running this script."
            )

        cursor = conn.cursor()

        # 1. USERS
        users = [
            ("admin", "AutoCare Administrator",
             "admin@autocare.local", "ADMIN"),

            ("staff01", "Service Staff",
             "staff@autocare.local", "STAFF")
        ]

        for username, full_name, email, role in users:
            cursor.execute("""
                INSERT INTO users
                (username, password_hash, full_name, email, role)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (username) DO NOTHING
            """, (
                username,
                hash_password(seed_password),
                full_name,
                email,
                role
            ))

        # 2. CUSTOMERS
        customers = [
            {
                "full_name": "Rahul Sharma",
                "phone": "9876500001",
                "email": "rahul@example.com",
                "address": "Miyapur",
                "city": "Hyderabad"
            },
            {
                "full_name": "Priya Reddy",
                "phone": "9876500002",
                "email": "priya@example.com",
                "address": "Kukatpally",
                "city": "Hyderabad"
            },
            {
                "full_name": "Arjun Kumar",
                "phone": "9876500003",
                "email": "arjun@example.com",
                "address": "Ameerpet",
                "city": "Hyderabad"
            },
            {
                "full_name": "Sneha Rao",
                "phone": "9876500004",
                "email": "sneha@example.com",
                "address": "LB Nagar",
                "city": "Hyderabad"
            },
            {
                "full_name": "Kiran Reddy",
                "phone": "9876500005",
                "email": "kiran@example.com",
                "address": "Secunderabad",
                "city": "Hyderabad"
            }
        ]

        for customer in customers:
            get_or_create_customer(cursor, customer)

        # 3. VEHICLES
        vehicles = [
            ("9876500001", "TS09AB1234", "Hyundai",
             "i20", 2022, "PETROL", "White", "CHASSIS001"),

            ("9876500002", "TS10CD5678", "Maruti Suzuki",
             "Swift", 2021, "PETROL", "Red", "CHASSIS002"),

            ("9876500003", "TS11EF9012", "Honda",
             "City", 2023, "PETROL", "Black", "CHASSIS003"),

            ("9876500004", "TS12GH3456", "Tata",
             "Nexon", 2022, "DIESEL", "Blue", "CHASSIS004"),

            ("9876500005", "TS13JK7890", "Mahindra",
             "XUV300", 2021, "DIESEL", "Silver", "CHASSIS005")
        ]

        for phone, registration, make, model, year, fuel, color, chassis in vehicles:

            cursor.execute(
                "SELECT customer_id FROM customers WHERE phone = %s LIMIT 1",
                (phone,)
            )

            customer_id = cursor.fetchone()[0]

            cursor.execute("""
                INSERT INTO vehicles
                (customer_id, registration_number, make, model,
                 manufacturing_year, fuel_type, color, chassis_number)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (registration_number) DO NOTHING
            """, (
                customer_id, registration, make, model,
                year, fuel, color, chassis
            ))

        # 4. MECHANICS
        mechanics = [
            {
                "full_name": "Ramesh Kumar",
                "phone": "9876510001",
                "specialization": "Engine Repair",
                "experience_years": 8
            },
            {
                "full_name": "Suresh Rao",
                "phone": "9876510002",
                "specialization": "Electrical Systems",
                "experience_years": 5
            },
            {
                "full_name": "Mahesh Reddy",
                "phone": "9876510003",
                "specialization": "Brake and Suspension",
                "experience_years": 6
            }
        ]

        for mechanic in mechanics:
            get_or_create_mechanic(cursor, mechanic)

        # 5. SPARE PARTS
        parts = [
            ("Engine Oil", "PART001", "Lubricants", 850, 30, 5),
            ("Oil Filter", "PART002", "Filters", 350, 25, 5),
            ("Air Filter", "PART003", "Filters", 450, 20, 5),
            ("Brake Pads", "PART004", "Brakes", 1200, 15, 5),
            ("Spark Plug", "PART005", "Ignition", 250, 40, 10),
            ("Car Battery", "PART006", "Electrical", 5500, 8, 3),
            ("Coolant", "PART007", "Fluids", 500, 20, 5),
            ("Wiper Blades", "PART008", "Accessories", 600, 15, 5),
            ("Clutch Plate", "PART009", "Transmission", 3200, 6, 2),
            ("Headlight Bulb", "PART010", "Electrical", 400, 20, 5)
        ]

        for name, code, category, price, stock, minimum in parts:
            cursor.execute("""
                INSERT INTO parts
                (part_name, part_code, category, unit_price,
                 stock_quantity, minimum_stock)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (part_code) DO NOTHING
            """, (name, code, category, price, stock, minimum))

        conn.commit()

        print("\n================================")
        print(" AUTOCARE SEEDING SUCCESSFUL!")
        print("================================")
        print("Users: 2")
        print("Customers: 5")
        print("Vehicles: 5")
        print("Mechanics: 3")
        print("Spare Parts: 10")
        print("================================")

        cursor.close()

    except Exception as e:
        conn.rollback()
        print("SEEDING ERROR:", repr(e))

    finally:
        conn.close()


if __name__ == "__main__":
    seed_database()
