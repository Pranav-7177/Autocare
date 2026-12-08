
from services.customer_service import add_customer

try:
    customer_id = add_customer(
        full_name="Backend Test Customer",
        phone="9998887776",
        email="backendtest@example.com",
        address="Miyapur",
        city="Hyderabad"
    )

    print("Customer added successfully!")
    print("Generated Customer ID:", customer_id)

except Exception as e:
    print("Error:", e)
