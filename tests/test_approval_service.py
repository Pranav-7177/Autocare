
from services.approval_service import (
    create_approval,
    get_all_approvals,
    get_approval_by_id,
    get_approvals_by_estimate,
    update_approval,
    delete_approval
)

from services.estimate_service import (
    create_repair_estimate,
    delete_repair_estimate
)


def test_approval_service():
    estimate_id = None
    approval_id = None

    try:
        print("\n--- SETUP: CREATE TEMPORARY ESTIMATE ---")

        estimate_id = create_repair_estimate(
            job_id=1,
            labour_cost=1500,
            parts_cost=2500,
            other_charges=300,
            tax_amount=774,
            notes="Temporary approval test estimate"
        )

        print("Temporary estimate ID:", estimate_id)

        print("\n--- TEST 1: CREATE APPROVAL ---")

        approval_id = create_approval(
            estimate_id=estimate_id,
            decision="APPROVED",
            customer_remarks="Customer approved the repairs",
            approved_amount=5074
        )

        print("Created approval ID:", approval_id)

        print("\n--- TEST 2: GET ALL APPROVALS ---")

        approvals = get_all_approvals()
        print("Total approvals:", len(approvals))

        print("\n--- TEST 3: GET APPROVAL BY ID ---")

        approval = get_approval_by_id(approval_id)
        print("Approval:", approval)

        assert approval is not None
        assert approval["decision"] == "APPROVED"

        print("\n--- TEST 4: GET APPROVALS BY ESTIMATE ---")

        estimate_approvals = get_approvals_by_estimate(estimate_id)
        print("Approvals for estimate:", len(estimate_approvals))

        assert len(estimate_approvals) == 1

        print("\n--- TEST 5: UPDATE APPROVAL ---")

        updated = update_approval(
            approval_id=approval_id,
            decision="REJECTED",
            customer_remarks="Customer changed their decision"
        )

        print("Update successful:", updated)

        updated_approval = get_approval_by_id(approval_id)
        print("Updated decision:", updated_approval["decision"])

        assert updated is True
        assert updated_approval["decision"] == "REJECTED"
        assert updated_approval["approved_amount"] is None

        print("\n--- TEST 6: DELETE APPROVAL ---")

        deleted = delete_approval(approval_id)
        print("Delete successful:", deleted)

        assert deleted is True
        assert get_approval_by_id(approval_id) is None

        approval_id = None

        print("\nALL 6 APPROVAL SERVICE TESTS PASSED!")

    finally:
        # Delete only records created by this test.
        if approval_id is not None:
            try:
                delete_approval(approval_id)
                print("Temporary approval cleaned up.")
            except Exception as error:
                print("Approval cleanup warning:", error)

        if estimate_id is not None:
            try:
                delete_repair_estimate(estimate_id)
                print("Temporary estimate cleaned up.")
            except Exception as error:
                print("Estimate cleanup warning:", error)


if __name__ == "__main__":
    test_approval_service()
