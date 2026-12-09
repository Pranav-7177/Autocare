from database.db_connection import get_connection
VALID_ASSIGNMENT_STATUSES = {
    "ASSIGNED",
    "IN_PROGRESS",
    "COMPLETED",
    "CANCELLED"
}

def validate_id(value, field_name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} must be a positive integer.")

# 1. CREATE JOB ASSIGNMENT
def create_assignment(
    job_id,
    mechanic_id,
    assigned_by=None,
    remarks=None
):
    validate_id(job_id, "Job ID")
    validate_id(mechanic_id, "Mechanic ID")

    if assigned_by is not None:
        validate_id(assigned_by, "Assigned by user ID")

    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO job_assignments (
                        job_id,
                        mechanic_id,
                        assigned_by,
                        assigned_at,
                        assignment_status,
                        remarks
                    )
                    VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s, %s)
                    RETURNING assignment_id
                    """,
                    (
                        job_id,
                        mechanic_id,
                        assigned_by,
                        "ASSIGNED",
                        remarks.strip() if remarks else None
                    )
                )
                return cur.fetchone()[0]
    finally:
        conn.close()

# 2. GET ALL ASSIGNMENTS
def get_all_assignments():
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT assignment_id, job_id, mechanic_id,
                       assigned_by, assigned_at, started_at,
                       completed_at, assignment_status, remarks
                FROM job_assignments
                ORDER BY assignment_id DESC
                """
            )
            return cur.fetchall()
    finally:
        conn.close()

# 3. GET ASSIGNMENT BY ID
def get_assignment_by_id(assignment_id):
    validate_id(assignment_id, "Assignment ID")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT assignment_id, job_id, mechanic_id,
                       assigned_by, assigned_at, started_at,
                       completed_at, assignment_status, remarks
                FROM job_assignments
                WHERE assignment_id = %s
                """,
                (assignment_id,)
            )
            return cur.fetchone()
    finally:
        conn.close()

# 4. GET ASSIGNMENTS BY JOB
def get_assignments_by_job(job_id):
    validate_id(job_id, "Job ID")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT assignment_id, job_id, mechanic_id,
                       assigned_by, assigned_at, started_at,
                       completed_at, assignment_status, remarks
                FROM job_assignments
                WHERE job_id = %s
                ORDER BY assignment_id DESC
                """,
                (job_id,)
            )
            return cur.fetchall()
    finally:
        conn.close()

# 5. UPDATE ASSIGNMENT STATUS
def update_assignment_status(assignment_id, new_status):
    validate_id(assignment_id, "Assignment ID")
    if not isinstance(new_status, str):
        raise ValueError("Assignment status must be text.")
    new_status = new_status.strip().upper()
    if new_status not in VALID_ASSIGNMENT_STATUSES:
        raise ValueError("Invalid assignment status.")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE job_assignments
                    SET assignment_status = %s,
                        started_at = CASE
                            WHEN %s = 'IN_PROGRESS'
                            THEN COALESCE(started_at, CURRENT_TIMESTAMP)
                            ELSE started_at
                        END,
                        completed_at = CASE
                            WHEN %s = 'COMPLETED'
                            THEN CURRENT_TIMESTAMP
                            ELSE completed_at
                        END
                    WHERE assignment_id = %s
                    RETURNING assignment_id
                    """,
                    (
                        new_status,
                        new_status,
                        new_status,
                        assignment_id
                    )
                )
                result = cur.fetchone()
                if result is None:
                    raise ValueError("Assignment not found.")
                return result[0]
    finally:
        conn.close()

# 6. UPDATE ASSIGNMENT REMARKS
def update_assignment_remarks(assignment_id, remarks):
    validate_id(assignment_id, "Assignment ID")
    if remarks is not None and not isinstance(remarks, str):
        raise ValueError("Remarks must be text.")
    remarks = remarks.strip() if remarks else None
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE job_assignments
                    SET remarks = %s
                    WHERE assignment_id = %s
                    RETURNING assignment_id
                    """,
                    (remarks, assignment_id)
                )
                result = cur.fetchone()
                if result is None:
                    raise ValueError("Assignment not found.")
                return result[0]
    finally:
        conn.close()

# 7. DELETE ASSIGNMENT
def delete_assignment(assignment_id):
    validate_id(assignment_id, "Assignment ID")
    conn = get_connection()
    if conn is None:
        raise ConnectionError("Could not connect to database.")

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM job_assignments
                    WHERE assignment_id = %s
                    RETURNING assignment_id
                    """,
                    (assignment_id,)
                )
                result = cur.fetchone()
                if result is None:
                    raise ValueError("Assignment not found.")
                return result[0]
    finally:
        conn.close()
