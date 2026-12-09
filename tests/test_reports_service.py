
from datetime import date

from services.reports_service import (
    get_dashboard_summary,
    get_job_status_report,
    get_revenue_report,
    get_monthly_revenue_report,
    get_mechanic_performance_report,
    get_inventory_report,
    get_popular_services_report,
    get_customer_report
)


def test_reports_service():

    print("\n--- TEST 1: DASHBOARD SUMMARY ---")

    summary = get_dashboard_summary()
    print("Dashboard summary:", summary)

    assert isinstance(summary, dict)
    assert "total_customers" in summary
    assert "total_vehicles" in summary
    assert "total_jobs" in summary
    assert "total_revenue" in summary

    print("Dashboard summary successful!")

    print("\n--- TEST 2: JOB STATUS REPORT ---")

    job_report = get_job_status_report()
    print("Job status report:", job_report)

    assert isinstance(job_report, list)

    print("Job status report successful!")

    print("\n--- TEST 3: REVENUE REPORT ---")

    revenue_report = get_revenue_report(
        start_date=date(2000, 1, 1),
        end_date=date.today()
    )

    print("Revenue report:", revenue_report)

    assert isinstance(revenue_report, dict)
    assert "total_revenue" in revenue_report
    assert "total_transactions" in revenue_report

    print("Revenue report successful!")

    print("\n--- TEST 4: MONTHLY REVENUE REPORT ---")

    monthly_report = get_monthly_revenue_report()
    print("Monthly revenue:", monthly_report)

    assert isinstance(monthly_report, list)

    print("Monthly revenue report successful!")

    print("\n--- TEST 5: MECHANIC PERFORMANCE REPORT ---")

    mechanic_report = get_mechanic_performance_report()
    print("Mechanic performance:", mechanic_report)

    assert isinstance(mechanic_report, list)

    print("Mechanic performance report successful!")

    print("\n--- TEST 6: INVENTORY REPORT ---")

    inventory_report = get_inventory_report()
    print("Inventory report:", inventory_report)

    assert isinstance(inventory_report, list)

    if inventory_report:
        assert "stock_status" in inventory_report[0]

    print("Inventory report successful!")

    print("\n--- TEST 7: POPULAR SERVICES REPORT ---")

    popular_services = get_popular_services_report()
    print("Popular services:", popular_services)

    assert isinstance(popular_services, list)

    print("Popular services report successful!")

    print("\n--- TEST 8: CUSTOMER REPORT ---")

    customer_report = get_customer_report()
    print("Customer report:", customer_report)

    assert isinstance(customer_report, list)

    print("Customer report successful!")

    print("\nALL 8 REPORTS SERVICE TESTS PASSED!")


if __name__ == "__main__":
    test_reports_service()
