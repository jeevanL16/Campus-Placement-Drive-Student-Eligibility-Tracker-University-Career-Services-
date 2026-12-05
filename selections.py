import sqlite3
from database import get_connection, close_connection


VALID_OFFER_STATUSES = ("Pending", "Offered", "Accepted", "Rejected")


def recalculate_student_placement_status(reg_no, conn=None):
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True

    try:
        cursor = conn.execute(
            """
            SELECT COUNT(*) FROM selections
            WHERE reg_no = ? AND offer_status IN ('Offered', 'Accepted')
            """,
            (reg_no,)
        )
        active_offers = cursor.fetchone()[0]
        new_status = "Placed" if active_offers > 0 else "Not Placed"

        conn.execute(
            "UPDATE students SET placed_status = ? WHERE reg_no = ?",
            (new_status, reg_no)
        )
        if should_close:
            conn.commit()

        return new_status

    finally:
        if should_close:
            close_connection(conn)


def record_selection(reg_no, company_id, round_cleared, offer_status="Offered"):
    reg_no = str(reg_no).strip() if reg_no else ""
    round_cleared = str(round_cleared).strip() if round_cleared else ""
    offer_status = str(offer_status).strip() if offer_status else "Offered"

    if not reg_no:
        return False, "Registration Number is required.", None
    if not company_id:
        return False, "Company Drive selection is required.", None
    if not round_cleared:
        return False, "Round Cleared cannot be empty.", None
    if offer_status not in VALID_OFFER_STATUSES:
        return False, f"Invalid offer status. Allowed: {', '.join(VALID_OFFER_STATUSES)}", None

    conn = get_connection()
    try:
        cur = conn.execute("SELECT name, placed_status FROM students WHERE reg_no = ?", (reg_no,))
        stu = cur.fetchone()
        if not stu:
            return False, f"Student '{reg_no}' not found in database.", None

        stu_name, current_placed_status = stu

        cur = conn.execute("SELECT company_name, job_role FROM companies WHERE company_id = ?", (company_id,))
        comp = cur.fetchone()
        if not comp:
            return False, f"Placement drive ID {company_id} not found in database.", None

        comp_name, job_role = comp

        cur = conn.execute(
            "SELECT selection_id FROM selections WHERE reg_no = ? AND company_id = ?",
            (reg_no, company_id)
        )
        if cur.fetchone():
            return False, (f"Duplicate selection: Student '{reg_no}' already has a record "
                           f"for '{comp_name} - {job_role}'."), None

        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO selections (reg_no, company_id, round_cleared, offer_status)
            VALUES (?, ?, ?, ?)
            """,
            (reg_no, company_id, round_cleared, offer_status)
        )
        new_sel_id = cursor.lastrowid

        recalculate_student_placement_status(reg_no, conn=conn)

        conn.commit()

        msg = (f"Offer recorded successfully for {stu_name} ({reg_no}) "
               f"at {comp_name} - {job_role}. Offer Status: '{offer_status}'.")
        return True, msg, new_sel_id

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database transaction error: {e}", None

    finally:
        close_connection(conn)


def get_all_selections():
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT sel.selection_id, sel.reg_no, s.name, c.company_name, c.job_role,
                   sel.round_cleared, sel.offer_status
            FROM selections AS sel
            JOIN students  AS s ON sel.reg_no     = s.reg_no
            JOIN companies AS c ON sel.company_id = c.company_id
            ORDER BY sel.selection_id DESC
            """
        )
        return cursor.fetchall()

    except sqlite3.Error as e:
        print(f"[ERROR] get_all_selections: {e}")
        return []

    finally:
        close_connection(conn)


def get_selection_by_id(selection_id):
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            SELECT sel.selection_id, sel.reg_no, s.name, sel.company_id,
                   c.company_name, c.job_role, sel.round_cleared, sel.offer_status
            FROM selections AS sel
            JOIN students  AS s ON sel.reg_no     = s.reg_no
            JOIN companies AS c ON sel.company_id = c.company_id
            WHERE sel.selection_id = ?
            """,
            (selection_id,)
        )
        return cursor.fetchone()

    except sqlite3.Error as e:
        print(f"[ERROR] get_selection_by_id: {e}")
        return None

    finally:
        close_connection(conn)


def update_selection(selection_id, round_cleared, offer_status):
    round_cleared = str(round_cleared).strip() if round_cleared else ""
    offer_status = str(offer_status).strip() if offer_status else ""

    if not round_cleared:
        return False, "Round Cleared cannot be empty."
    if offer_status not in VALID_OFFER_STATUSES:
        return False, f"Offer Status must be one of: {', '.join(VALID_OFFER_STATUSES)}"

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT reg_no FROM selections WHERE selection_id = ?",
            (selection_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False, f"Selection ID {selection_id} not found."

        reg_no = row[0]

        conn.execute(
            """
            UPDATE selections
            SET round_cleared = ?, offer_status = ?
            WHERE selection_id = ?
            """,
            (round_cleared, offer_status, selection_id)
        )

        new_status = recalculate_student_placement_status(reg_no, conn=conn)

        conn.commit()
        return True, f"Selection ID {selection_id} updated. Student {reg_no} is now '{new_status}'."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database update error: {e}"

    finally:
        close_connection(conn)


def delete_selection(selection_id):
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT reg_no FROM selections WHERE selection_id = ?",
            (selection_id,)
        )
        row = cursor.fetchone()
        if not row:
            return False, f"Selection ID {selection_id} not found."

        reg_no = row[0]

        conn.execute("DELETE FROM selections WHERE selection_id = ?", (selection_id,))

        new_status = recalculate_student_placement_status(reg_no, conn=conn)

        conn.commit()
        return True, f"Selection ID {selection_id} deleted. Student {reg_no} placement status: '{new_status}'."

    except sqlite3.Error as e:
        conn.rollback()
        return False, f"Database deletion error: {e}"

    finally:
        close_connection(conn)


if __name__ == "__main__":
    from database import initialize_database

    print("=" * 60)
    print("SELECTION & OFFER MODULE — SELF-TEST")
    print("=" * 60)

    initialize_database()
    passed = 0
    failed = 0

    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no LIKE 'SEL-%'")
    conn.execute("DELETE FROM students WHERE reg_no LIKE 'SEL-%'")
    conn.execute("DELETE FROM companies WHERE company_name = 'SelectionTestCorp'")

    conn.execute(
        "INSERT INTO students (reg_no, name, dept, cgpa, backlogs, placed_status) "
        "VALUES ('SEL-001', 'Karan Mehta', 'MCA', 8.2, 0, 'Not Placed')"
    )
    conn.execute(
        "INSERT INTO companies (company_name, job_role, package_lpa, min_cgpa, max_backlogs, drive_date) "
        "VALUES ('SelectionTestCorp', 'Backend Dev', 9.0, 7.5, 0, '2026-12-18')"
    )
    conn.commit()
    cur = conn.execute("SELECT company_id FROM companies WHERE company_name = 'SelectionTestCorp'")
    comp_id = cur.fetchone()[0]
    close_connection(conn)

    print("\nTest 1: Record offer for SEL-001...")
    ok, msg, sel_id = record_selection("SEL-001", comp_id, "Technical Round", "Offered")
    if ok and sel_id:
        conn = get_connection()
        cur = conn.execute("SELECT placed_status FROM students WHERE reg_no = 'SEL-001'")
        status = cur.fetchone()[0]
        close_connection(conn)
        if status == "Placed":
            print(f"  PASSED — Offer recorded (ID: {sel_id}) and student status updated to 'Placed'.")
            passed += 1
        else:
            print(f"  FAILED — Student status is {status}")
            failed += 1
    else:
        print(f"  FAILED — {msg}")
        failed += 1

    print("\nTest 2: Prevent duplicate selection for SEL-001 and same drive...")
    ok, err, _ = record_selection("SEL-001", comp_id, "Final HR", "Accepted")
    if not ok and "duplicate" in err.lower():
        print(f"  PASSED — Duplicate blocked: {err}")
        passed += 1
    else:
        print(f"  FAILED — Duplicate accepted or wrong error: ok={ok}, err={err}")
        failed += 1

    print("\nTest 3: Fetch all selections...")
    all_sels = get_all_selections()
    if len(all_sels) >= 1:
        print(f"  PASSED — Found {len(all_sels)} selections. Latest: {all_sels[0][1]} - {all_sels[0][3]}")
        passed += 1
    else:
        print(f"  FAILED — No selections returned.")
        failed += 1

    print("\nTest 4: Update selection to 'Rejected' (student should become 'Not Placed')...")
    ok, msg = update_selection(sel_id, "HR Interview", "Rejected")
    conn = get_connection()
    cur = conn.execute("SELECT placed_status FROM students WHERE reg_no = 'SEL-001'")
    status = cur.fetchone()[0]
    close_connection(conn)
    if ok and status == "Not Placed":
        print(f"  PASSED — {msg} (Verified student is now 'Not Placed')")
        passed += 1
    else:
        print(f"  FAILED — Status: {status}, msg: {msg}")
        failed += 1

    print("\nTest 5: Update selection to 'Accepted' (student should become 'Placed')...")
    ok, msg = update_selection(sel_id, "Offer Letter Released", "Accepted")
    conn = get_connection()
    cur = conn.execute("SELECT placed_status FROM students WHERE reg_no = 'SEL-001'")
    status = cur.fetchone()[0]
    close_connection(conn)
    if ok and status == "Placed":
        print(f"  PASSED — {msg} (Verified student is now 'Placed')")
        passed += 1
    else:
        print(f"  FAILED — Status: {status}, msg: {msg}")
        failed += 1

    print("\nTest 6: Delete selection (student has no offers left -> 'Not Placed')...")
    ok, msg = delete_selection(sel_id)
    conn = get_connection()
    cur = conn.execute("SELECT placed_status FROM students WHERE reg_no = 'SEL-001'")
    status = cur.fetchone()[0]
    close_connection(conn)
    if ok and status == "Not Placed":
        print(f"  PASSED — {msg} (Verified student recalculated to 'Not Placed')")
        passed += 1
    else:
        print(f"  FAILED — Status: {status}, msg: {msg}")
        failed += 1

    print("\nCleaning up test data...")
    conn = get_connection()
    conn.execute("DELETE FROM selections WHERE reg_no = 'SEL-001'")
    conn.execute("DELETE FROM students WHERE reg_no = 'SEL-001'")
    conn.execute("DELETE FROM companies WHERE company_id = ?", (comp_id,))
    conn.commit()
    close_connection(conn)

    total = passed + failed
    print("=" * 60)
    print(f"RESULTS: {passed}/{total} tests PASSED, {failed}/{total} FAILED")
    if failed == 0:
        print("ALL TESTS PASSED — selections.py is ready!")
    print("=" * 60)
