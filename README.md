# Campus Placement Drive & Student Eligibility Tracker

A standalone desktop application built with **Python**, **Tkinter / ttk**, and **SQLite3** for University Career Services to manage student records, campus placement drives, candidate eligibility filtering, and job offers.

---

## Features

- **Placement Drive / Dashboard:**
  - Live summary cards for Total Students, Placed Students, Unplaced Pool, Placement Drives, and Selection Records.
  - Linked `Company Name` and `Job Role` dropdowns (`ttk.Combobox`).
  - `Minimum CGPA Cutoff` selector (`ttk.Spinbox`) and Department filter (`MCA Cybersecurity`, `MCA Data Science`, `MSc Data Science`).
  - Eligible Student Shortlist displayed in a sortable `ttk.Treeview`.
  - One-click **Record Offer** workflow that saves selection records and updates student placement status atomically.
- **Student Management:**
  - Full Create, Read, Update, and Delete (CRUD) operations.
  - Real-time search by name or registration number and filtering by department.
  - Input validation for registration number format, CGPA (`0.0–10.0`), non-negative backlogs, and resume URLs.
- **Company & Drive Management:**
  - Full CRUD for placement drives (company name, job role, package in LPA, minimum CGPA, max backlogs, and drive date in `YYYY-MM-DD`).
  - Search drives by company name or job role.
- **Selection & Offer Management:**
  - Track interview rounds cleared and offer statuses (`Pending`, `Offered`, `Accepted`, `Rejected`).
  - Automatic recalculation of a student's `placed_status` whenever an offer is updated or deleted.
  - Foreign-key protection (`ON DELETE RESTRICT`) preventing accidental deletion of students or drives with selection history.

---

## Project Structure

```text
├── main.py                # Tkinter/ttk GUI application
├── database.py            # SQLite connection and table initialization
├── students.py            # Student CRUD, search, and validation
├── companies.py           # Company/drive CRUD, search, and validation
├── eligibility.py         # Eligibility filtering queries and cutoff logic
├── selections.py          # Offer management and placement status sync
├── seed_demo_data.py      # Sample dataset generator
├── placement_tracker.db   # Local SQLite database
└── README.md
```

---

## Database Schema (`SQLite3`)

- `students(reg_no PK, name, dept, cgpa, backlogs, resume_link, placed_status)`
- `companies(company_id PK, company_name, job_role, package_lpa, min_cgpa, max_backlogs, drive_date)`
- `selections(selection_id PK, reg_no FK, company_id FK, round_cleared, offer_status)`

All SQL operations use parameterized queries (`?` placeholders) with foreign keys enabled (`PRAGMA foreign_keys = ON`).

---

## How to Run

### Requirements
- Python 3.10+ (uses Python standard library only — `tkinter`, `ttk`, `sqlite3`, `re`, `datetime`)

### Launch the Application
```bash
python main.py
```

### Reset / Load Demo Data (Optional)
```bash
python seed_demo_data.py
```
