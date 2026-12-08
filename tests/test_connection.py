
from database.db_connection import get_connection

conn = get_connection()

if conn:
    cursor = conn.cursor()

    cursor.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        AND table_type = 'BASE TABLE'
        ORDER BY table_name;
    """)

    tables = cursor.fetchall()

    print("\nTotal tables:", len(tables))

    for table in tables:
        print("-", table[0])

    cursor.close()
    conn.close()
else:
    print("Connection failed!")
