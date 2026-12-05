import sqlite3
import re

from database import get_connection, close_connection


def validate_student(reg_no, name, dept, cgpa_str, backlogs_str, resume_link):

    reg_no = reg_no.strip()
    if not reg_no:
        return False, "Registration Number is required."

    if not re.match(r'^[A-Za-z0-9\-_/]{3,20}$', reg_no):
        return False, ("Registration Number must be 3–20 characters.\n"
                       "Allowed: letters, digits, hyphen (-), underscore (_), slash (/).")

    name = name.strip()
    if not name:
        return False, "Student Name is required."

    dept = dept.strip()
    if not dept:
        return False, "Department is required."

    try:
        cgpa = float(cgpa_str)
    except ValueError:
        return False, "CGPA must be a valid number (e.g., 8.5)."

    if cgpa < 0 or cgpa > 10:
        return False, "CGPA must be between 0.0 and 10.0."

    try:
        backlogs = int(backlogs_str)
    except ValueError:
        return False, "Backlogs must be a whole number (e.g., 0, 1, 2)."

    if backlogs < 0:
        return False, "Backlogs cannot be negative."

    resume_link = str(resume_link).strip() if resume_link else ""
    if resume_link:
        if not re.match(r'^https?://', resume_link):
            return False, "Resume Link must start with http:// or https:// (or leave blank)."

    return True, {
        "reg_no": reg_no,
        "name": name,
        "dept": dept,
        "cgpa": cgpa,
        "backlogs": backlogs,
        "resume_link": resume_link if resume_link else None,
    }


def add_student(reg_no, name, dept, cgpa_str, backlogs_str, resume_link):
    is_valid, result = validate_student(reg_no, name, dept, cgpa_str, backlogs_str, resume_link)
    if not is_valid:
        return False, result

    d = result
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO students (reg_no, name, dept, cgpa, backlogs, resume_link) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (d["reg_no"], d["name"], d["dept"], d["cgpa"], d["backlogs"], d["resume_link"])
        )
        conn.commit()
        return True, f"Student '{d['reg_no']}' added successfully."

    except sqlite3.IntegrityError:
        return False, f"A student with Registration Number '{d['reg_no']}' already exists."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"

    finally:
        close_connection(conn)


def get_all_students():
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT reg_no, name, dept, cgpa, backlogs, resume_link, placed_status "
            "FROM students ORDER BY name"
        )
        rows = cursor.fetchall()
        return rows

    except sqlite3.Error as e:
        print(f"[ERROR] get_all_students: {e}")
        return []

    finally:
        close_connection(conn)


def get_student_by_reg_no(reg_no):
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT reg_no, name, dept, cgpa, backlogs, resume_link, placed_status "
            "FROM students WHERE reg_no = ?",
            (reg_no,)
        )
        row = cursor.fetchone()
        return row

    except sqlite3.Error as e:
        print(f"[ERROR] get_student_by_reg_no: {e}")
        return None

    finally:
        close_connection(conn)


def update_student(reg_no, name, dept, cgpa_str, backlogs_str, resume_link):
    is_valid, result = validate_student(reg_no, name, dept, cgpa_str, backlogs_str, resume_link)
    if not is_valid:
        return False, result

    d = result

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM students WHERE reg_no = ?", (d["reg_no"],)
        )
        if cursor.fetchone()[0] == 0:
            return False, f"No student found with Registration Number '{d['reg_no']}'."

        conn.execute(
            "UPDATE students SET name = ?, dept = ?, cgpa = ?, backlogs = ?, resume_link = ? "
            "WHERE reg_no = ?",
            (d["name"], d["dept"], d["cgpa"], d["backlogs"], d["resume_link"], d["reg_no"])
        )
        conn.commit()
        return True, f"Student '{d['reg_no']}' updated successfully."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"

    finally:
        close_connection(conn)


def delete_student(reg_no):
    reg_no = reg_no.strip()
    if not reg_no:
        return False, "Registration Number is required to delete a student."

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM students WHERE reg_no = ?", (reg_no,)
        )
        if cursor.fetchone()[0] == 0:
            return False, f"No student found with Registration Number '{reg_no}'."

        conn.execute("DELETE FROM students WHERE reg_no = ?", (reg_no,))
        conn.commit()
        return True, f"Student '{reg_no}' deleted successfully."

    except sqlite3.IntegrityError:
        return False, (f"Cannot delete student '{reg_no}'.\n"
                       f"This student has selection/offer records.\n"
                       f"Please remove those records first.")

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"

    finally:
        close_connection(conn)


def search_students(keyword):
    keyword = keyword.strip()
    if not keyword:
        return get_all_students()

    conn = get_connection()
    try:
        search_pattern = f"%{keyword}%"

        cursor = conn.execute(
            "SELECT reg_no, name, dept, cgpa, backlogs, resume_link, placed_status "
            "FROM students "
            "WHERE reg_no LIKE ? OR name LIKE ? "
            "ORDER BY name",
            (search_pattern, search_pattern)
        )
        rows = cursor.fetchall()
        return rows

    except sqlite3.Error as e:
        print(f"[ERROR] search_students: {e}")
        return []

    finally:
        close_connection(conn)


if __name__ == "__main__":
    from database import initialize_database

    print("=" * 60)
    print("STUDENT MODULE — SELF-TEST")
    print("=" * 60)

    initialize_database()

    passed = 0
    failed = 0

    print("\nTest 1: Validate a correct student...")
    ok, result = validate_student("MCA-001", "Rahul Sharma", "MCA", "8.5", "0",
                                  "https://resume.io/rahul")
    if ok and result["cgpa"] == 8.5 and result["backlogs"] == 0:
        print("  PASSED — Valid student accepted, cgpa=8.5, backlogs=0")
        passed += 1
    else:
        print(f"  FAILED — {result}")
        failed += 1

    print("\nTest 2: Validate empty registration number...")
    ok, msg = validate_student("", "Test", "MCA", "8", "0", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — Empty reg_no was accepted!")
        failed += 1

    print("\nTest 3: Validate CGPA = 11.5 (out of range)...")
    ok, msg = validate_student("T-001", "Test", "MCA", "11.5", "0", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — CGPA 11.5 was accepted!")
        failed += 1

    print("\nTest 4: Validate backlogs = -2 (negative)...")
    ok, msg = validate_student("T-001", "Test", "MCA", "8", "-2", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — Negative backlogs accepted!")
        failed += 1

    print("\nTest 5: Validate resume link 'ftp://bad.url'...")
    ok, msg = validate_student("T-001", "Test", "MCA", "8", "0", "ftp://bad.url")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — ftp:// URL was accepted!")
        failed += 1

    print("\nTest 6: Validate CGPA = 'abc' (not a number)...")
    ok, msg = validate_student("T-001", "Test", "MCA", "abc", "0", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — 'abc' was accepted as CGPA!")
        failed += 1

    print("\nTest 7: Add student MCA-T01...")
    ok, msg = add_student("MCA-T01", "Amit Kumar", "MCA", "8.5", "0",
                          "https://resume.io/amit")
    if ok:
        print(f"  PASSED — {msg}")
        passed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 8: Add student MCA-T02...")
    ok, msg = add_student("MCA-T02", "Priya Verma", "MCA", "7.2", "1",
                          "https://resume.io/priya")
    if ok:
        print(f"  PASSED — {msg}")
        passed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 9: Add student MCA-T03 (no resume link)...")
    ok, msg = add_student("MCA-T03", "Sneha Gupta", "MCA", "6.0", "3", "")
    if ok:
        print(f"  PASSED — {msg}")
        passed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 10: Add duplicate reg_no MCA-T01...")
    ok, msg = add_student("MCA-T01", "Different Name", "BCA", "7.0", "0", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — Duplicate was accepted!")
        failed += 1

    print("\nTest 11: Get all students...")
    rows = get_all_students()
    if len(rows) >= 3:
        print(f"  PASSED — Found {len(rows)} students:")
        for r in rows:
            print(f"    {r[0]:10s}  {r[1]:20s}  CGPA={r[3]}  Backlogs={r[4]}  Status={r[6]}")
        passed += 1
    else:
        print(f"  FAILED — Expected at least 3 students, got {len(rows)}")
        failed += 1

    print("\nTest 12: Get student MCA-T01 by reg_no...")
    row = get_student_by_reg_no("MCA-T01")
    if row and row[0] == "MCA-T01" and row[1] == "Amit Kumar":
        print(f"  PASSED — Found: {row[0]} - {row[1]}")
        passed += 1
    else:
        print(f"  FAILED — Got: {row}")
        failed += 1

    print("\nTest 13: Get student FAKE-999 (should not exist)...")
    row = get_student_by_reg_no("FAKE-999")
    if row is None:
        print("  PASSED — Correctly returned None for non-existent student")
        passed += 1
    else:
        print(f"  FAILED — Should be None, got: {row}")
        failed += 1

    print("\nTest 14: Search for 'amit'...")
    results = search_students("amit")
    if len(results) >= 1 and "Amit" in results[0][1]:
        print(f"  PASSED — Found {len(results)} match(es): {results[0][1]}")
        passed += 1
    else:
        print(f"  FAILED — Expected to find 'Amit Kumar', got: {results}")
        failed += 1

    print("\nTest 15: Search for 'T02' (partial reg_no match)...")
    results = search_students("T02")
    if len(results) >= 1 and "MCA-T02" in results[0][0]:
        print(f"  PASSED — Found: {results[0][0]} - {results[0][1]}")
        passed += 1
    else:
        print(f"  FAILED — Expected MCA-T02, got: {results}")
        failed += 1

    print("\nTest 16: Search with empty keyword (should return all)...")
    results = search_students("")
    if len(results) >= 3:
        print(f"  PASSED — Empty search returned all {len(results)} students")
        passed += 1
    else:
        print(f"  FAILED — Expected all students, got {len(results)}")
        failed += 1

    print("\nTest 17: Update MCA-T02 CGPA from 7.2 to 8.0...")
    ok, msg = update_student("MCA-T02", "Priya Verma", "MCA", "8.0", "0",
                             "https://resume.io/priya-updated")
    if ok:
        row = get_student_by_reg_no("MCA-T02")
        if row and row[3] == 8.0 and row[4] == 0:
            print(f"  PASSED — {msg} (verified: CGPA={row[3]}, backlogs={row[4]})")
            passed += 1
        else:
            print(f"  FAILED — Update said OK but values don't match: {row}")
            failed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 18: Update FAKE-999 (should fail)...")
    ok, msg = update_student("FAKE-999", "Nobody", "BCA", "5.0", "0", "")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — Updated a student that doesn't exist!")
        failed += 1

    print("\nTest 19: Delete MCA-T03...")
    ok, msg = delete_student("MCA-T03")
    if ok:
        row = get_student_by_reg_no("MCA-T03")
        if row is None:
            print(f"  PASSED — {msg} (verified: not found)")
            passed += 1
        else:
            print(f"  FAILED — Delete said OK but student still exists!")
            failed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 20: Delete MCA-T01 with a selection record (FK test)...")
    conn = get_connection()
    conn.execute(
        "INSERT INTO companies (company_name, job_role, package_lpa, min_cgpa, "
        "max_backlogs, drive_date) VALUES (?, ?, ?, ?, ?, ?)",
        ("Test Corp", "Developer", 5.0, 7.0, 2, "2026-12-01")
    )
    conn.commit()
    cursor = conn.execute("SELECT company_id FROM companies WHERE company_name = 'Test Corp'")
    comp_id = cursor.fetchone()[0]
    conn.execute(
        "INSERT INTO selections (reg_no, company_id, round_cleared, offer_status) "
        "VALUES (?, ?, ?, ?)",
        ("MCA-T01", comp_id, "Technical Round", "Offered")
    )
    conn.commit()
    close_connection(conn)

    ok, msg = delete_student("MCA-T01")
    if not ok and "selection" in msg.lower():
        print(f"  PASSED — Correctly blocked: {msg}")
        passed += 1
    else:
        print(f"  FAILED — Expected FK error, got: ok={ok}, msg={msg}")
        failed += 1

    print("\nTest 21: Delete FAKE-999 (should fail)...")
    ok, msg = delete_student("FAKE-999")
    if not ok:
        print(f"  PASSED — Rejected: {msg}")
        passed += 1
    else:
        print("  FAILED — Deleted a student that doesn't exist!")
        failed += 1

    print("\nCleaning up test data...")
    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no IN ('MCA-T01', 'MCA-T02', 'MCA-T03')")
    conn.execute("DELETE FROM students WHERE reg_no IN ('MCA-T01', 'MCA-T02', 'MCA-T03')")
    conn.execute("DELETE FROM companies WHERE company_name = 'Test Corp'")
    conn.commit()
    close_connection(conn)

    total = passed + failed
    print(f"\n{'=' * 60}")
    print(f"RESULTS: {passed}/{total} tests PASSED, {failed}/{total} FAILED")
    if failed == 0:
        print("ALL TESTS PASSED — students.py is ready!")
    else:
        print("SOME TESTS FAILED — please review the output above.")
    print("=" * 60)
