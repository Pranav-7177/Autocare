
from services.customer_service import (
    add_customer,
    delete_customer,
    get_customer_by_id
)

try:
    # 1. Create a temporary test customer
    customer_id = add_customer(
        full_name="Temporary Delete Test",
        phone="9000012345",
        email="delete.test@example.com",
        address="Test Address",
        city="Hyderabad"
    )

    print("Temporary customer created!")
    print("Customer ID:", customer_id)

    # 2. Delete the temporary customer
    deleted_id = delete_customer(customer_id)

    print("\nCustomer deleted successfully!")
    print("Deleted Customer ID:", deleted_id)

    # 3. Verify deletion
    customer = get_customer_by_id(customer_id)

    if customer is None:
        print("\nVERIFICATION PASSED!")
        print("Customer no longer exists in database.")
    else:
        print("\nVERIFICATION FAILED!")
        print("Customer still exists.")

except Exception as e:
    print("ERROR:", repr(e))
