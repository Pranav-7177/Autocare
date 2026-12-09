
from datetime import date, timedelta

from services.estimate_service import (
    create_repair_estimate,
    get_all_estimates,
    get_estimate_by_id,
    get_estimates_by_job,
    update_repair_estimate,
    update_estimate_status,
    delete_repair_estimate
)


def test_estimate_service():
    estimate_id = None

    try:
        print("\n--- TEST 1: CREATE ESTIMATE ---")

        estimate_id = create_repair_estimate(
            job_id=1,
            labour_cost=1500,
            parts_cost=2500,
            other_charges=300,
            tax_amount=774,
            valid_until=date.today() + timedelta(days=15),
            notes="Test repair estimate"
        )

        print("Created estimate ID:", estimate_id)

        print("\n--- TEST 2: GET ALL ESTIMATES ---")
        estimates = get_all_estimates()
        print("Total estimates:", len(estimates))

        print("\n--- TEST 3: GET ESTIMATE BY ID ---")
        estimate = get_estimate_by_id(estimate_id)
        print("Estimate:", estimate)

        assert estimate is not None
        assert estimate["total_estimated_cost"] == 5074

        print("\n--- TEST 4: GET ESTIMATES BY JOB ---")
        job_estimates = get_estimates_by_job(1)
        print("Estimates for job 1:", len(job_estimates))

        print("\n--- TEST 5: UPDATE ESTIMATE ---")
        updated = update_repair_estimate(
            estimate_id=estimate_id,
            labour_cost=2000,
            parts_cost=3000,
            other_charges=400,
            tax_amount=972,
            valid_until=date.today() + timedelta(days=20),
            notes="Updated test estimate"
        )

        print("Update successful:", updated)

        updated_estimate = get_estimate_by_id(estimate_id)
        print("Updated total:", updated_estimate["total_estimated_cost"])

        assert updated is True
        assert updated_estimate["total_estimated_cost"] == 6372

        print("\n--- TEST 6: UPDATE ESTIMATE STATUS ---")
        status_updated = update_estimate_status(
            estimate_id,
            "SENT"
        )

        print("Status update successful:", status_updated)
        print("Current status:", get_estimate_by_id(estimate_id)["estimate_status"])

        assert status_updated is True

        print("\n--- TEST 7: DELETE TEST ESTIMATE ---")
        deleted = delete_repair_estimate(estimate_id)
        print("Delete successful:", deleted)

        assert deleted is True
        assert get_estimate_by_id(estimate_id) is None

        estimate_id = None
        print("\nALL 7 ESTIMATE SERVICE TESTS PASSED!")

    finally:
        # Clean up only the temporary estimate created by this test.
        if estimate_id is not None:
            try:
                delete_repair_estimate(estimate_id)
                print("Temporary test estimate cleaned up.")
            except Exception as error:
                print("Cleanup warning:", error)


if __name__ == "__main__":
    test_estimate_service()
