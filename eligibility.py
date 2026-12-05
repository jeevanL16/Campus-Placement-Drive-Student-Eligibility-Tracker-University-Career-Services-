import sqlite3
from database import get_connection, close_connection


def get_distinct_company_names():
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT DISTINCT company_name FROM companies ORDER BY company_name ASC"
        )
        return [row[0] for row in cursor.fetchall()]
    except sqlite3.Error as e:
        print(f"[ERROR] get_distinct_company_names: {e}")
        return []
    finally:
        close_connection(conn)


def get_roles_for_company(company_name):
    company_name = str(company_name).strip() if company_name else ""
    if not company_name:
        return []

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT job_role FROM companies WHERE company_name = ? ORDER BY job_role ASC",
            (company_name,)
        )
        return [row[0] for row in cursor.fetchall()]
    except sqlite3.Error as e:
        print(f"[ERROR] get_roles_for_company: {e}")
        return []
    finally:
        close_connection(conn)


def get_drive_details(company_name, job_role):
    company_name = str(company_name).strip() if company_name else ""
    job_role = str(job_role).strip() if job_role else ""
    if not company_name or not job_role:
        return None

    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT company_id, company_name, job_role, package_lpa,
                   min_cgpa, max_backlogs, drive_date
            FROM companies
            WHERE company_name = ? AND job_role = ?
            ORDER BY company_id DESC
            LIMIT 1
            """,
            (company_name, job_role)
        )
        row = cursor.fetchone()
        if not row:
            return None

        return {
            "company_id": row[0],
            "company_name": row[1],
            "job_role": row[2],
            "package_lpa": row[3],
            "min_cgpa": row[4],
            "max_backlogs": row[5],
            "drive_date": row[6]
        }
    except sqlite3.Error as e:
        print(f"[ERROR] get_drive_details: {e}")
        return None
    finally:
        close_connection(conn)


def filter_eligible_students(company_id, dashboard_cutoff_str="0.0"):
    if not company_id:
        return False, "Please select both a Company Name and a Job Role.", None

    try:
        dashboard_cutoff = float(dashboard_cutoff_str)
    except (ValueError, TypeError):
        return False, "Minimum CGPA Cutoff must be a valid number between 0.0 and 10.0.", None

    if dashboard_cutoff < 0.0 or dashboard_cutoff > 10.0:
        return False, "Minimum CGPA Cutoff must be between 0.0 and 10.0.", None

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT min_cgpa, max_backlogs, company_name, job_role FROM companies WHERE company_id = ?",
            (company_id,)
        )
        drive = cursor.fetchone()
        if not drive:
            return False, f"Placement drive ID {company_id} not found in database.", None

        company_min_cgpa, max_backlogs, company_name, job_role = drive

        effective_cutoff = max(float(company_min_cgpa), dashboard_cutoff)

        cursor = conn.execute(
            """
            SELECT s.reg_no, s.name, s.dept, s.cgpa, s.backlogs, s.resume_link
            FROM students AS s
            WHERE s.cgpa >= ?
              AND s.backlogs <= ?
              AND s.placed_status = 'Not Placed'
              AND NOT EXISTS (
                  SELECT 1
                  FROM selections AS x
                  WHERE x.reg_no = s.reg_no
                    AND x.company_id = ?
              )
            ORDER BY s.cgpa DESC, s.name ASC
            """,
            (effective_cutoff, max_backlogs, company_id)
        )
        eligible_students = cursor.fetchall()

        info = {
            "company_name": company_name,
            "job_role": job_role,
            "company_min_cgpa": company_min_cgpa,
            "dashboard_cutoff": dashboard_cutoff,
            "effective_cutoff": effective_cutoff,
            "max_backlogs": max_backlogs,
            "count": len(eligible_students)
        }

        return True, eligible_students, info

    except sqlite3.Error as e:
        return False, f"Database query error: {e}", None

    finally:
        close_connection(conn)


if __name__ == "__main__":
    from database import initialize_database

    print("=" * 60)
    print("ELIGIBILITY FILTER MODULE — SELF-TEST")
    print("=" * 60)

    initialize_database()
    passed = 0
    failed = 0

    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no LIKE 'EL-%'")
    conn.execute("DELETE FROM students WHERE reg_no LIKE 'EL-%'")
    conn.execute("DELETE FROM companies WHERE company_name = 'EligibilityCorp'")

    conn.execute(
        """
        INSERT INTO companies (company_name, job_role, package_lpa, min_cgpa, max_backlogs, drive_date)
        VALUES ('EligibilityCorp', 'Cloud Engineer', 8.0, 7.0, 1, '2026-12-25')
        """
    )
    conn.commit()
    cur = conn.execute("SELECT company_id FROM companies WHERE company_name = 'EligibilityCorp'")
    drive_id = cur.fetchone()[0]

    test_students = [
        ('EL-001', 'Ankit Eligible', 'MCA', 8.5, 0, 'https://resume.io/ankit', 'Not Placed'),
        ('EL-002', 'Bhavna Borderline', 'MCA', 7.2, 1, 'https://resume.io/bhavna', 'Not Placed'),
        ('EL-003', 'Chetan LowCGPA', 'MCA', 6.8, 0, None, 'Not Placed'),
        ('EL-004', 'Deepa Backlogs', 'MCA', 9.0, 2, None, 'Not Placed'),
        ('EL-005', 'Esha AlreadyPlaced', 'MCA', 9.5, 0, 'https://resume.io/esha', 'Placed'),
        ('EL-006', 'Farhan AlreadySelected', 'MCA', 8.8, 0, None, 'Not Placed')
    ]
    for s in test_students:
        conn.execute("INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?)", s)

    conn.execute(
        "INSERT INTO selections (reg_no, company_id, round_cleared, offer_status) VALUES ('EL-006', ?, 'HR', 'Offered')",
        (drive_id,)
    )
    conn.commit()
    close_connection(conn)

    print("\nTest 1: Fetch distinct company names...")
    names = get_distinct_company_names()
    if "EligibilityCorp" in names:
        print(f"  PASSED — Found EligibilityCorp in names: {names}")
        passed += 1
    else:
        print(f"  FAILED — Names: {names}")
        failed += 1

    print("\nTest 2: Fetch roles for EligibilityCorp...")
    roles = get_roles_for_company("EligibilityCorp")
    if "Cloud Engineer" in roles:
        print(f"  PASSED — Found role: {roles}")
        passed += 1
    else:
        print(f"  FAILED — Roles: {roles}")
        failed += 1

    print("\nTest 3: Standard filtering (company min 7.0, dashboard cutoff 0.0)...")
    ok, eligible, info = filter_eligible_students(drive_id, "0.0")
    eligible_regs = [s[0] for s in eligible]
    if ok and set(eligible_regs) == {"EL-001", "EL-002"}:
        print(f"  PASSED — Exactly EL-001 and EL-002 eligible. Effective cutoff: {info['effective_cutoff']}")
        passed += 1
    else:
        print(f"  FAILED — Expected ['EL-001', 'EL-002'], got {eligible_regs}")
        failed += 1

    print("\nTest 4: Higher dashboard cutoff (8.0 > company 7.0)...")
    ok, eligible8, info8 = filter_eligible_students(drive_id, "8.0")
    eligible_regs8 = [s[0] for s in eligible8]
    if ok and eligible_regs8 == ["EL-001"] and info8["effective_cutoff"] == 8.0:
        print(f"  PASSED — Stricter cutoff 8.0 applied, only EL-001 eligible.")
        passed += 1
    else:
        print(f"  FAILED — Got: {eligible_regs8}")
        failed += 1

    print("\nTest 5: Weaker dashboard cutoff (6.0 < company 7.0)...")
    ok, eligible6, info6 = filter_eligible_students(drive_id, "6.0")
    eligible_regs6 = [s[0] for s in eligible6]
    if ok and set(eligible_regs6) == {"EL-001", "EL-002"} and info6["effective_cutoff"] == 7.0:
        print("  PASSED — Company minimum 7.0 enforced despite 6.0 dashboard cutoff.")
        passed += 1
    else:
        print(f"  FAILED — Company minimum breached: {eligible_regs6}")
        failed += 1

    print("\nTest 6: Invalid cutoff string ('invalid')...")
    ok, err, _ = filter_eligible_students(drive_id, "invalid")
    if not ok:
        print(f"  PASSED — Rejected: {err}")
        passed += 1
    else:
        print("  FAILED — Accepted invalid cutoff.")
        failed += 1

    print("\nCleaning up test data...")
    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no LIKE 'EL-%'")
    conn.execute("DELETE FROM students WHERE reg_no LIKE 'EL-%'")
    conn.execute("DELETE FROM companies WHERE company_id = ?", (drive_id,))
    conn.commit()
    close_connection(conn)

    total = passed + failed
    print("=" * 60)
    print(f"RESULTS: {passed}/{total} tests PASSED, {failed}/{total} FAILED")
    if failed == 0:
        print("ALL TESTS PASSED — eligibility.py is ready!")
    print("=" * 60)
