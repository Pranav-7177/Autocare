
from services.job_service import (
    get_all_job_cards,
    get_job_by_id,
    get_jobs_by_vehicle
)

try:
    print("\n--- ALL JOB CARDS ---")
    jobs = get_all_job_cards()
    for job in jobs:
        print(job)

    print("\n--- JOB BY ID ---")
    job = get_job_by_id(1)
    print(job)

    print("\n--- JOBS BY VEHICLE ---")
    vehicle_jobs = get_jobs_by_vehicle(8)
    for job in vehicle_jobs:
        print(job)

except Exception as e:
    print("ERROR:", repr(e))
