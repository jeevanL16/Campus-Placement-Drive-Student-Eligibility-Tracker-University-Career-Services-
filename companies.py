import sqlite3
from datetime import datetime

from database import get_connection, close_connection


def validate_company(company_name, job_role, package_lpa_str, min_cgpa_str,
                     max_backlogs_str, drive_date_str):
    company_name = str(company_name).strip() if company_name else ""
    if not company_name:
        return False, "Company Name is required."

    job_role = str(job_role).strip() if job_role else ""
    if not job_role:
        return False, "Job Role is required."

    try:
        package_lpa = float(package_lpa_str)
    except (ValueError, TypeError):
        return False, "Package (LPA) must be a valid positive number (e.g., 6.5)."

    if package_lpa < 0:
        return False, "Package (LPA) cannot be negative."

    try:
        min_cgpa = float(min_cgpa_str)
    except (ValueError, TypeError):
        return False, "Minimum CGPA must be a valid number (e.g., 7.0)."

    if min_cgpa < 0 or min_cgpa > 10:
        return False, "Minimum CGPA must be between 0.0 and 10.0."

    try:
        max_backlogs = int(max_backlogs_str)
    except (ValueError, TypeError):
        return False, "Maximum Backlogs must be a whole number (e.g., 0, 1, 2)."

    if max_backlogs < 0:
        return False, "Maximum Backlogs cannot be negative."

    drive_date_str = str(drive_date_str).strip() if drive_date_str else ""
    if not drive_date_str:
        return False, "Drive Date is required (format: YYYY-MM-DD)."

    try:
        parsed_date = datetime.strptime(drive_date_str, "%Y-%m-%d")
        formatted_date = parsed_date.strftime("%Y-%m-%d")
    except ValueError:
        return False, "Drive Date must be a valid calendar date in YYYY-MM-DD format (e.g., 2026-12-15)."

    return True, {
        "company_name": company_name,
        "job_role": job_role,
        "package_lpa": package_lpa,
        "min_cgpa": min_cgpa,
        "max_backlogs": max_backlogs,
        "drive_date": formatted_date
    }


def add_company(company_name, job_role, package_lpa_str, min_cgpa_str,
                max_backlogs_str, drive_date_str):
    is_valid, result = validate_company(
        company_name, job_role, package_lpa_str, min_cgpa_str, max_backlogs_str, drive_date_str
    )
    if not is_valid:
        return False, result, None

    d = result
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO companies (company_name, job_role, package_lpa,
                                   min_cgpa, max_backlogs, drive_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (d["company_name"], d["job_role"], d["package_lpa"],
             d["min_cgpa"], d["max_backlogs"], d["drive_date"])
        )
        conn.commit()
        new_id = cursor.lastrowid
        return True, f"Placement drive for '{d['company_name']} - {d['job_role']}' added successfully.", new_id

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}", None

    finally:
        close_connection(conn)


def get_all_companies():
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT company_id, company_name, job_role, package_lpa,
                   min_cgpa, max_backlogs, drive_date
            FROM companies
            ORDER BY drive_date DESC, company_name ASC
            """
        )
        return cursor.fetchall()

    except sqlite3.Error as e:
        print(f"[ERROR] get_all_companies: {e}")
        return []

    finally:
        close_connection(conn)


def get_company_by_id(company_id):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT company_id, company_name, job_role, package_lpa,
                   min_cgpa, max_backlogs, drive_date
            FROM companies
            WHERE company_id = ?
            """,
            (company_id,)
        )
        return cursor.fetchone()

    except sqlite3.Error as e:
        print(f"[ERROR] get_company_by_id: {e}")
        return None

    finally:
        close_connection(conn)


def update_company(company_id, company_name, job_role, package_lpa_str,
                   min_cgpa_str, max_backlogs_str, drive_date_str):
    is_valid, result = validate_company(
        company_name, job_role, package_lpa_str, min_cgpa_str, max_backlogs_str, drive_date_str
    )
    if not is_valid:
        return False, result

    d = result
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT COUNT(*) FROM companies WHERE company_id = ?", (company_id,))
        if cursor.fetchone()[0] == 0:
            return False, f"Drive with ID {company_id} not found."

        conn.execute(
            """
            UPDATE companies
            SET company_name = ?, job_role = ?, package_lpa = ?,
                min_cgpa = ?, max_backlogs = ?, drive_date = ?
            WHERE company_id = ?
            """,
            (d["company_name"], d["job_role"], d["package_lpa"],
             d["min_cgpa"], d["max_backlogs"], d["drive_date"], company_id)
        )
        conn.commit()
        return True, f"Drive ID {company_id} ('{d['company_name']}') updated successfully."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"

    finally:
        close_connection(conn)


def delete_company(company_id):
    conn = get_connection()
    try:
        cursor = conn.execute("SELECT company_name, job_role FROM companies WHERE company_id = ?", (company_id,))
        row = cursor.fetchone()
        if not row:
            return False, f"Drive with ID {company_id} not found."

        comp_name, role = row

        conn.execute("DELETE FROM companies WHERE company_id = ?", (company_id,))
        conn.commit()
        return True, f"Drive '{comp_name} - {role}' (ID {company_id}) deleted successfully."

    except sqlite3.IntegrityError:
        return False, (f"Cannot delete drive ID {company_id} ('{comp_name} - {role}').\n"
                       f"There are existing student selection/offer records linked to this drive.\n"
                       f"Please remove those selection records first.")

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"

    finally:
        close_connection(conn)


def search_companies(keyword):
    keyword = str(keyword).strip() if keyword else ""
    if not keyword:
        return get_all_companies()

    conn = get_connection()
    try:
        search_pattern = f"%{keyword}%"
        cursor = conn.execute(
            """
            SELECT company_id, company_name, job_role, package_lpa,
                   min_cgpa, max_backlogs, drive_date
            FROM companies
            WHERE company_name LIKE ? OR job_role LIKE ?
            ORDER BY drive_date DESC, company_name ASC
            """,
            (search_pattern, search_pattern)
        )
        return cursor.fetchall()

    except sqlite3.Error as e:
        print(f"[ERROR] search_companies: {e}")
        return []

    finally:
        close_connection(conn)


if __name__ == "__main__":
    from database import initialize_database

    print("=" * 60)
    print("COMPANY MODULE — SELF-TEST")
    print("=" * 60)

    initialize_database()

    passed = 0
    failed = 0

    print("\nTest 1: Validating valid company drive...")
    ok, res = validate_company("TCS", "System Engineer", "7.0", "6.5", "1", "2026-12-20")
    if ok and res["package_lpa"] == 7.0 and res["min_cgpa"] == 6.5:
        print("  PASSED — Valid drive accepted.")
        passed += 1
    else:
        print(f"  FAILED — {res}")
        failed += 1

    print("\nTest 2: Invalid date check (2026-02-31)...")
    ok, err = validate_company("TCS", "Dev", "7.0", "6.5", "1", "2026-02-31")
    if not ok:
        print(f"  PASSED — Rejected: {err}")
        passed += 1
    else:
        print("  FAILED — Invalid date was accepted.")
        failed += 1

    print("\nTest 3: Negative package check (-4.5)...")
    ok, err = validate_company("TCS", "Dev", "-4.5", "6.5", "1", "2026-12-20")
    if not ok:
        print(f"  PASSED — Rejected: {err}")
        passed += 1
    else:
        print("  FAILED — Negative package accepted.")
        failed += 1

    print("\nTest 4: Add company drive...")
    ok, msg, cid1 = add_company("Google", "Associate Software Engineer", "18.0", "8.5", "0", "2026-12-10")
    if ok and cid1:
        print(f"  PASSED — {msg} (ID: {cid1})")
        passed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 5: Add second drive (Infosys)...")
    ok, msg, cid2 = add_company("Infosys", "Specialist Programmer", "9.5", "7.0", "1", "2026-12-15")
    if ok and cid2:
        print(f"  PASSED — {msg} (ID: {cid2})")
        passed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 6: Retrieve all companies...")
    comps = get_all_companies()
    if len(comps) >= 2:
        print(f"  PASSED — Found {len(comps)} companies.")
        passed += 1
    else:
        print(f"  FAILED — Expected >= 2 companies, got {len(comps)}")
        failed += 1

    print("\nTest 7: Get company by ID...")
    c = get_company_by_id(cid1)
    if c and c[1] == "Google":
        print(f"  PASSED — Found company: {c[1]} - {c[2]}")
        passed += 1
    else:
        print(f"  FAILED — Company not found or mismatch: {c}")
        failed += 1

    print("\nTest 8: Search companies for 'info'...")
    search_res = search_companies("info")
    if len(search_res) >= 1 and search_res[0][1] == "Infosys":
        print(f"  PASSED — Found: {search_res[0][1]}")
        passed += 1
    else:
        print(f"  FAILED — Search failed: {search_res}")
        failed += 1

    print("\nTest 9: Update company package to 20.0 LPA...")
    ok, msg = update_company(cid1, "Google", "Associate Software Engineer", "20.0", "8.5", "0", "2026-12-10")
    c_updated = get_company_by_id(cid1)
    if ok and c_updated and c_updated[3] == 20.0:
        print(f"  PASSED — {msg}")
        passed += 1
    else:
        print(f"  FAILED — Update failed: {msg}")
        failed += 1

    print("\nTest 10: Foreign key delete protection...")
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO students (reg_no, name, dept, cgpa, backlogs) VALUES ('TEST-STU', 'Test', 'CS', 8.0, 0)")
    conn.execute("INSERT INTO selections (reg_no, company_id, round_cleared, offer_status) VALUES ('TEST-STU', ?, 'Tech Round', 'Offered')", (cid2,))
    conn.commit()
    close_connection(conn)

    ok, msg = delete_company(cid2)
    if not ok and "selection" in msg.lower():
        print(f"  PASSED — Foreign key restricted deletion: {msg}")
        passed += 1
    else:
        print(f"  FAILED — Expected FK restriction, got ok={ok}, msg={msg}")
        failed += 1

    print("\nTest 11: Normal delete company...")
    ok, msg = delete_company(cid1)
    if ok and get_company_by_id(cid1) is None:
        print(f"  PASSED — {msg}")
        passed += 1
    else:
        print(f"  FAILED — Delete failed: {msg}")
        failed += 1

    print("\nCleaning up test data...")
    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no = 'TEST-STU'")
    conn.execute("DELETE FROM students WHERE reg_no = 'TEST-STU'")
    conn.execute("DELETE FROM companies WHERE company_id IN (?, ?)", (cid1, cid2))
    conn.commit()
    close_connection(conn)

    total = passed + failed
    print("=" * 60)
    print(f"RESULTS: {passed}/{total} tests PASSED, {failed}/{total} FAILED")
    if failed == 0:
        print("ALL TESTS PASSED — companies.py is ready!")
    print("=" * 60)
