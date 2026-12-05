# Campus Placement Drive & Student Eligibility Tracker

A standalone desktop application built using **Python 3**, **Tkinter / ttk**, and **SQLite3** for University Career Services to manage student records, campus placement drives, multi-criteria student eligibility filtering, and job offer tracking.

Developed as an **MCA III Semester Python Mini-Project** using Python standard libraries only (zero third-party dependencies, no external web frameworks or cloud services).

---

## 1. Project Objectives & Core Capabilities

1. Maintain student academic and placement profiles across departments (**MCA Cybersecurity**, **MCA Data Science**, **MSc Data Science**).
2. Manage recruiting company placement drives with package, minimum CGPA, maximum backlog limits, and drive dates.
3. Shortlist eligible candidates dynamically using both company requirements and an adjustable minimum CGPA cutoff.
4. Record interview rounds cleared and job offers while automatically synchronizing student placement status (`Placed` / `Not Placed`).
5. Protect historical placement records using relational database constraints (`FOREIGN KEY ... ON DELETE RESTRICT`) and parameterized SQL queries.

---

## 2. Project Structure

```text
├── main.py                # Tkinter / ttk desktop GUI, event bindings, and 4-tab Notebook
├── database.py            # SQLite3 connection lifecycle, PRAGMA foreign_keys, and schema setup
├── students.py            # Student CRUD operations, search, and input validation
├── companies.py           # Company & drive CRUD operations, search, and date/numeric validation
├── eligibility.py         # Multi-parameter eligibility filter and company/role lookups
├── selections.py          # Offer management, atomic transactions, and status synchronization
├── seed_demo_data.py      # Demo dataset generator (60 students, 55+ companies & selections)
├── placement_tracker.db   # Pre-populated local SQLite3 database
└── README.md              # Project documentation
```

---

## 3. Architecture & Technical Alignment

### A. GUI Design & Layout (Tkinter / ttk)
- Structured single-window desktop interface built with `tk.Tk` and organized using a 4-tab `ttk.Notebook`:
  1. **Placement Drive / Dashboard:**
     - 5 live KPI summary cards (`Total Students`, `Placed Students`, `Eligible / Unplaced`, `Placement Drives`, `Selection Records`) reflecting real-time database counts.
     - Linked `Company Name` and `Job Role` selectors (`ttk.Combobox`), `Minimum CGPA Cutoff` (`ttk.Spinbox`, 0.0–10.0 in 0.1 steps), and Department filter (`ttk.Combobox`).
     - **Filter Candidates** and **Reset Cutoff** actions, plus **Eligible Student Shortlist** (`ttk.Treeview` with vertical/horizontal scrollbars and clickable column sorting).
     - **Record Offer** action with `Round Cleared` entry and live selected-candidate indicator.
  2. **Student Management:**
     - Aligned `grid()` form for Registration No., Name, Department (`MCA Cybersecurity`, `MCA Data Science`, `MSc Data Science`), CGPA, Backlogs, Resume Link, and Placement Status badge.
     - Full CRUD buttons (`Add Student`, `Update Student`, `Delete Student`, `Clear Fields`, `Refresh`), real-time search box, department filter, and `ttk.Treeview` directory.
  3. **Company & Drive Management:**
     - Aligned `grid()` form for Company Name, Job Role, Package (LPA), Minimum CGPA, Max Allowed Backlogs, and Drive Date (`YYYY-MM-DD` with a **Today** helper button).
     - Full CRUD buttons, live search, and `ttk.Treeview` drive directory.
  4. **Selection & Offer Management:**
     - Record new selections directly (`Record Selection`) or select an existing row to `Update Selection` or `Delete Selection`.
     - Filter records by Offer Status (`All`, `Pending`, `Offered`, `Accepted`, `Rejected`) or search keyword.
- Consistent `pack()` and `grid()` geometry management with clean spacing, zebra-striped table rows, and `tkinter.messagebox` alerts (`showinfo`, `showwarning`, `showerror`, `askyesno`).

### B. Database Schema & Connection (`database.py` & `placement_tracker.db`)
- Managed via `sqlite3.connect(DB_FILE)` with `PRAGMA foreign_keys = ON` activated on every connection (`get_connection()`), explicit `conn.commit()` / `conn.rollback()`, and safe cleanup (`close_connection()`).
- **Normalized Relational Schema (3 Tables):**

```text
students (reg_no PK, name, dept, cgpa, backlogs, resume_link, placed_status)
companies (company_id PK AUTOINCREMENT, company_name, job_role, package_lpa, min_cgpa, max_backlogs, drive_date)
selections (selection_id PK AUTOINCREMENT, reg_no FK, company_id FK, round_cleared, offer_status)
```

| Table | Primary Key | Constraints & Foreign Keys |
|---|---|---|
| `students` | `reg_no` (`TEXT`) | `cgpa` CHECK `(0–10)`, `backlogs` CHECK `(>= 0)`, `placed_status` IN `('Not Placed', 'Placed')` |
| `companies` | `company_id` (`INTEGER AUTOINCREMENT`) | `package_lpa >= 0`, `min_cgpa` `(0–10)`, `max_backlogs >= 0` |
| `selections` | `selection_id` (`INTEGER AUTOINCREMENT`) | `reg_no` → `students(reg_no)` `ON DELETE RESTRICT`, `company_id` → `companies(company_id)` `ON DELETE RESTRICT`, `offer_status` IN `('Pending', 'Offered', 'Accepted', 'Rejected')` |

### C. CRUD Operations, Business Logic & SQL Safety
- **100% Parameterized Queries:** Every `SELECT`, `INSERT`, `UPDATE`, and `DELETE` statement across `students.py`, `companies.py`, `eligibility.py`, and `selections.py` uses `?` placeholders with parameter tuples—never string concatenation—preventing SQL Injection attacks.
- **Eligibility Filtering (`eligibility.py`):**
  - Calculates `effective_cutoff = max(company_min_cgpa, dashboard_cutoff)` so dashboard cutoffs can tighten shortlists without ever weakening a company's minimum CGPA rule.
  - Filters candidates where `cgpa >= effective_cutoff`, `backlogs <= max_backlogs`, `placed_status = 'Not Placed'`, and `NOT EXISTS` in `selections` for the selected `company_id`.
- **Transactional Consistency (`selections.py`):**
  - Recording an `'Offered'` or `'Accepted'` selection inserts into `selections` and updates `students.placed_status = 'Placed'` inside a single atomic transaction (with `conn.rollback()` on failure).
  - Updating an offer status (e.g., to `'Rejected'`) or deleting a selection calls `recalculate_student_placement_status()`, automatically updating the student to `'Not Placed'` if no `'Offered'` or `'Accepted'` records remain.

### D. Input Validation & Exception Handling
- **Form Validation (`validate_student`, `validate_company`):**
  - Non-empty checks on all required fields.
  - Regex validation for Registration Number (`^[A-Za-z0-9\-_/]{3,20}$`) and Resume URL (`^https?://` when supplied).
  - `ValueError` handling for numeric conversions (`CGPA` 0.0–10.0, `Package LPA` >= 0, `Backlogs` integer >= 0) and calendar date validation (`datetime.strptime(drive_date, "%Y-%m-%d")`).
- **Database Exception Handling:**
  - `sqlite3.IntegrityError` catches duplicate registration numbers, duplicate drive selections, and `ON DELETE RESTRICT` violations when deleting a student or company referenced by `selections`.
  - `sqlite3.Error` catches unexpected database failures, rolls back transactions safely, and shows clear `messagebox` dialogs instead of raw stack traces.

### E. Tkinter Event Bindings (`main.py`)
- `<<NotebookTabChanged>>`: Refreshes table views, dropdowns, and KPI cards when switching tabs.
- `<<ComboboxSelected>>`: Links `Company Name` → `Job Role` dropdowns and updates live Department/Status filters.
- `<<TreeviewSelect>>`: Populates form fields when clicking any table row and locks immutable primary keys during edits.
- `<KeyRelease>`: Enables live search across Student, Company, and Selection tables.
- `<Return>` & `Spinbox(command=...)`: Triggers live eligibility re-filtering when adjusting the minimum CGPA cutoff.
- Heading `command` callbacks: Sorts any `ttk.Treeview` column numerically or alphabetically with `▲` / `▼` indicators.

---

## 4. Demonstration Dataset (`placement_tracker.db`)

The repository ships with pre-populated sample records for demonstration:
- **60 Students:** 20 in `MCA Cybersecurity`, 20 in `MCA Data Science`, and 20 in `MSc Data Science`
- **57 Company Placement Drives:** Across Cybersecurity, Data Science, Analytics, and Software/Cloud roles
- **56 Selection & Offer Records:** Spanning `Accepted`, `Offered`, `Pending`, and `Rejected` statuses with synchronized student placement flags

---

## 5. How to Run & Inspect

### Prerequisites
- Python 3.10 or higher (uses built-in `tkinter`, `ttk`, `sqlite3`, `re`, `datetime`, `os`, `ctypes`)

### Launch the GUI Application
```bash
python main.py
```

### Reset / Re-seed Sample Data
```bash
python seed_demo_data.py
```

### Inspect SQLite Tables from CLI
```bash
sqlite3 placement_tracker.db ".tables"
sqlite3 placement_tracker.db ".schema"
sqlite3 -box placement_tracker.db "SELECT reg_no, name, dept, cgpa, placed_status FROM students LIMIT 10;"
```
