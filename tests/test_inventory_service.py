
from services.inventory_service import (
    add_part,
    get_all_parts,
    get_part_by_id,
    update_part,
    delete_part,
    update_stock_quantity,
    get_low_stock_parts
)


def test_inventory_service():
    part_id = None

    try:
        print("\n--- TEST 1: ADD PART ---")

        part_id = add_part(
            part_name="Test Brake Pad",
            part_code="TEST-BP-001",
            unit_price=1200,
            category="Brakes",
            description="Temporary test brake pad",
            stock_quantity=20,
            minimum_stock=5,
            supplier_name="Test Supplier"
        )

        print("Created Part ID:", part_id)

        part = get_part_by_id(part_id)
        assert part is not None
        assert part["stock_quantity"] == 20

        print("\n--- TEST 2: GET ALL PARTS ---")

        parts = get_all_parts()
        print("Total parts:", len(parts))

        print("\n--- TEST 3: GET PART BY ID ---")

        part = get_part_by_id(part_id)
        print("Part:", part)

        assert part["part_name"] == "Test Brake Pad"

        print("\n--- TEST 4: UPDATE PART ---")

        updated = update_part(
            part_id=part_id,
            part_name="Updated Test Brake Pad",
            part_code="TEST-BP-001",
            unit_price=1350,
            category="Brakes",
            description="Updated temporary test part",
            minimum_stock=8,
            supplier_name="Updated Test Supplier"
        )

        print("Update successful:", updated)

        assert updated is True

        print("\n--- TEST 5: UPDATE STOCK ---")

        # IN: 20 + 10 = 30
        stock = update_stock_quantity(
            part_id,
            "IN",
            10,
            remarks="Test stock received"
        )
        print("Stock after IN:", stock)
        assert stock == 30

        # OUT: 30 - 3 = 27
        stock = update_stock_quantity(
            part_id,
            "OUT",
            3,
            remarks="Test stock issued"
        )
        print("Stock after OUT:", stock)
        assert stock == 27

        # ADJUSTMENT: set physical count to 25
        stock = update_stock_quantity(
            part_id,
            "ADJUSTMENT",
            25,
            remarks="Test physical stock count"
        )
        print("Stock after adjustment:", stock)
        assert stock == 25

        print("\n--- TEST 6: GET LOW STOCK PARTS ---")

        low_stock = get_low_stock_parts()
        print("Low stock parts:", len(low_stock))

        # Set the temporary part to its minimum quantity.
        stock = update_stock_quantity(
            part_id,
            "ADJUSTMENT",
            8,
            remarks="Testing low stock alert"
        )

        low_stock = get_low_stock_parts()

        assert any(
            item["part_id"] == part_id
            for item in low_stock
        )

        print("Low stock detection successful!")

        print("\n--- TEST 7: DELETE PART ---")

        # Delete the test part's movement history first,
        # because the part may be referenced by stock_movements.
        from database.db_connection import get_connection

        conn = get_connection()

        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM stock_movements
                        WHERE part_id = %s;
                    """, (part_id,))
        finally:
            conn.close()

        deleted = delete_part(part_id)
        print("Delete successful:", deleted)

        assert deleted is True
        assert get_part_by_id(part_id) is None

        part_id = None

        print("\nALL 7 INVENTORY SERVICE TESTS PASSED!")

    finally:
        if part_id is not None:
            print(
                "WARNING: Test part remains in database. "
                "Part ID:", part_id
            )


if __name__ == "__main__":
    test_inventory_service()
