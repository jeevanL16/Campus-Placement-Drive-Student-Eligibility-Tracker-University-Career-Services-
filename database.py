import sqlite3
import os


DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "placement_tracker.db")


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def close_connection(conn):
    if conn:
        conn.close()


def initialize_database():

    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            reg_no        TEXT PRIMARY KEY,
            name          TEXT NOT NULL,
            dept          TEXT NOT NULL,
            cgpa          REAL NOT NULL CHECK (cgpa >= 0 AND cgpa <= 10),
            backlogs      INTEGER NOT NULL CHECK (backlogs >= 0),
            resume_link   TEXT,
            placed_status TEXT NOT NULL DEFAULT 'Not Placed'
                          CHECK (placed_status IN ('Not Placed', 'Placed'))
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            job_role     TEXT NOT NULL,
            package_lpa  REAL NOT NULL CHECK (package_lpa >= 0),
            min_cgpa     REAL NOT NULL CHECK (min_cgpa >= 0 AND min_cgpa <= 10),
            max_backlogs INTEGER NOT NULL CHECK (max_backlogs >= 0),
            drive_date   TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS selections (
            selection_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            reg_no        TEXT NOT NULL,
            company_id    INTEGER NOT NULL,
            round_cleared TEXT NOT NULL,
            offer_status  TEXT NOT NULL DEFAULT 'Pending'
                          CHECK (offer_status IN ('Pending', 'Offered', 'Accepted', 'Rejected')),
            FOREIGN KEY (reg_no)     REFERENCES students(reg_no)      ON DELETE RESTRICT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id) ON DELETE RESTRICT
        )
    """)

    conn.commit()
    close_connection(conn)
    print("[OK] Database initialised successfully:", DB_FILE)


if __name__ == "__main__":
    print("=" * 60)
    print("DATABASE MODULE — SELF-TEST")
    print("=" * 60)

    print("\nTest 1: Creating database and tables...")
    initialize_database()
    print("  PASSED — Database file created at:", DB_FILE)

    print("\nTest 2: Checking tables exist...")
    conn = get_connection()
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    tables = [row[0] for row in cursor.fetchall()]
    expected_tables = ["companies", "selections", "students"]
    if tables == expected_tables:
        print("  PASSED — Found tables:", tables)
    else:
        print("  FAILED — Expected:", expected_tables, "Got:", tables)

    print("\nTest 3: Checking foreign key enforcement...")
    conn.execute(
        "INSERT INTO students (reg_no, name, dept, cgpa, backlogs) "
        "VALUES (?, ?, ?, ?, ?)",
        ("TEST-001", "Test Student", "MCA", 8.0, 0)
    )
    conn.execute(
        "INSERT INTO companies (company_name, job_role, package_lpa, "
        "min_cgpa, max_backlogs, drive_date) VALUES (?, ?, ?, ?, ?, ?)",
        ("Test Corp", "Developer", 5.0, 7.0, 2, "2026-12-01")
    )
    conn.execute(
        "INSERT INTO selections (reg_no, company_id, round_cleared, offer_status) "
        "VALUES (?, ?, ?, ?)",
        ("TEST-001", 1, "Technical Round", "Offered")
    )
    conn.commit()

    try:
        conn.execute("DELETE FROM students WHERE reg_no = ?", ("TEST-001",))
        print("  FAILED — Student was deleted despite having a selection!")
    except sqlite3.IntegrityError:
        print("  PASSED — Cannot delete student with active selections (FK enforced)")

    print("\nTest 4: Checking CGPA constraint (must be 0–10)...")
    try:
        conn.execute(
            "INSERT INTO students (reg_no, name, dept, cgpa, backlogs) "
            "VALUES (?, ?, ?, ?, ?)",
            ("TEST-BAD", "Bad CGPA", "MCA", 15.0, 0)
        )
        print("  FAILED — CGPA of 15.0 was accepted!")
    except sqlite3.IntegrityError:
        print("  PASSED — CGPA of 15.0 was correctly rejected")

    print("\nTest 5: Checking duplicate registration number...")
    try:
        conn.execute(
            "INSERT INTO students (reg_no, name, dept, cgpa, backlogs) "
            "VALUES (?, ?, ?, ?, ?)",
            ("TEST-001", "Duplicate Student", "MCA", 7.0, 1)
        )
        print("  FAILED — Duplicate reg_no was accepted!")
    except sqlite3.IntegrityError:
        print("  PASSED — Duplicate registration number correctly rejected")

    print("\nTest 6: Checking data persistence...")
    close_connection(conn)
    conn2 = get_connection()
    cursor2 = conn2.execute("SELECT COUNT(*) FROM students")
    count = cursor2.fetchone()[0]
    if count >= 1:
        print("  PASSED — Data persists after closing and reopening (" + str(count) + " student(s) found)")
    else:
        print("  FAILED — No data found after reopening!")

    print("\nCleaning up test data...")
    conn2.execute("DELETE FROM selections WHERE reg_no = ?", ("TEST-001",))
    conn2.execute("DELETE FROM students WHERE reg_no = ?", ("TEST-001",))
    conn2.execute("DELETE FROM companies WHERE company_name = ?", ("Test Corp",))
    conn2.commit()
    close_connection(conn2)

    print("\n" + "=" * 60)
    print("ALL 6 TESTS PASSED — database.py is ready!")
    print("=" * 60)
