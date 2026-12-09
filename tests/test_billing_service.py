
from services.billing_service import (
    create_invoice,
    get_all_invoices,
    get_invoice_by_id,
    get_invoice_by_job,
    update_invoice,
    update_payment_status,
    delete_invoice,
    record_payment,
    get_payments_by_invoice,
    get_all_payments
)


def test_billing_service():
    invoice_id = None
    payment_id = None

    try:
        print("\n--- TEST 1: CREATE INVOICE ---")

        # Use existing job ID 1 from our earlier tests.
        invoice_id = create_invoice(
            job_id=1,
            labour_cost=2000,
            parts_cost=2500,
            other_charges=300,
            tax_amount=450,
            discount=250,
            notes="Temporary billing test"
        )

        print("Invoice ID:", invoice_id)

        invoice = get_invoice_by_id(invoice_id)
        assert invoice is not None
        assert invoice["grand_total"] == 5000

        print("Invoice created successfully!")

        print("\n--- TEST 2: GET ALL INVOICES ---")
        invoices = get_all_invoices()
        print("Total invoices:", len(invoices))
        assert any(item["invoice_id"] == invoice_id for item in invoices)

        print("\n--- TEST 3: GET INVOICE BY ID ---")
        invoice = get_invoice_by_id(invoice_id)
        print("Invoice:", invoice)
        assert invoice["invoice_id"] == invoice_id

        print("\n--- TEST 4: GET INVOICE BY JOB ---")
        invoice = get_invoice_by_job(1)
        print("Invoice by job:", invoice)
        assert invoice["invoice_id"] == invoice_id

        print("\n--- TEST 5: UPDATE INVOICE ---")
        updated = update_invoice(
            invoice_id=invoice_id,
            labour_cost=2200,
            parts_cost=2600,
            other_charges=300,
            tax_amount=500,
            discount=100,
            notes="Updated temporary billing test"
        )

        print("Update successful:", updated)

        invoice = get_invoice_by_id(invoice_id)
        print("Updated total:", invoice["grand_total"])
        assert invoice["grand_total"] == 5500

        print("\n--- TEST 6: RECORD PAYMENT ---")
        payment_id = record_payment(
            invoice_id=invoice_id,
            amount=2000,
            payment_method="UPI",
            transaction_reference="TEST-TXN-001",
            remarks="Temporary payment test"
        )

        print("Payment ID:", payment_id)

        invoice = get_invoice_by_id(invoice_id)
        print("Payment status:", invoice["payment_status"])
        assert invoice["payment_status"] == "PARTIALLY_PAID"

        print("\n--- TEST 7: GET PAYMENTS BY INVOICE ---")
        payments = get_payments_by_invoice(invoice_id)
        print("Payments:", payments)
        assert any(item["payment_id"] == payment_id for item in payments)

        print("\n--- TEST 8: GET ALL PAYMENTS ---")
        all_payments = get_all_payments()
        print("Total payments:", len(all_payments))
        assert any(item["payment_id"] == payment_id for item in all_payments)

        print("\n--- TEST 9: UPDATE PAYMENT STATUS ---")
        status = update_payment_status(payment_id, "FAILED")
        print("Invoice status after failed payment:", status)
        assert status == "UNPAID"

        status = update_payment_status(payment_id, "SUCCESS")
        print("Invoice status after successful payment:", status)
        assert status == "PARTIALLY_PAID"

        print("\n--- TEST 10: COMPLETE PAYMENT ---")
        second_payment_id = record_payment(
            invoice_id=invoice_id,
            amount=3500,
            payment_method="CASH",
            remarks="Remaining temporary payment"
        )

        invoice = get_invoice_by_id(invoice_id)
        print("Final payment status:", invoice["payment_status"])
        assert invoice["payment_status"] == "PAID"

        print("\n--- CLEANUP TEST DATA ---")

        from database.db_connection import get_connection

        conn = get_connection()
        try:
            with conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        DELETE FROM payments
                        WHERE invoice_id = %s;
                    """, (invoice_id,))
        finally:
            conn.close()

        deleted = delete_invoice(invoice_id)
        assert deleted is True
        assert get_invoice_by_id(invoice_id) is None

        invoice_id = None
        payment_id = None

        print("\nALL 10 BILLING SERVICE TESTS PASSED!")

    finally:
        if invoice_id is not None:
            print(
                "\nWARNING: Test invoice remains in database. "
                "Invoice ID:", invoice_id
            )


if __name__ == "__main__":
    test_billing_service()
