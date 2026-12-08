
import psycopg2
import os

def get_connection():
    try:
        password = os.getenv("AUTOCARE_DB_PASSWORD")

        if not password:
            raise ValueError("AUTOCARE_DB_PASSWORD is not configured")

        conn = psycopg2.connect(
            host="localhost",
            database="autocare_db",
            user="postgres",
            password=password,
            port=5432
        )

        print("Database connected successfully!")
        return conn

    except Exception as e:
        print("DATABASE ERROR:", repr(e))
        return None
