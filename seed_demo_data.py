import database


def get_demo_records():
    first_names = [
        "Aarav", "Aakash", "Aditi", "Akshay", "Ananya", "Ankit", "Anjali", "Arjun",
        "Bhavna", "Chetan", "Deepa", "Dev", "Divya", "Esha", "Farhan", "Gaurav",
        "Harsh", "Ishita", "Karan", "Kavita", "Kiran", "Manish", "Meera", "Neha",
        "Nikhil", "Pooja", "Pranav", "Priya", "Rahul", "Riya", "Rohan", "Rohit",
        "Sakshi", "Saurabh", "Shreya", "Siddharth", "Sneha", "Suresh", "Tanvi", "Vikas"
    ]
    last_names = [
        "Sharma", "Verma", "Nair", "Patel", "Menon", "Tiwari", "Sen", "Rao",
        "Gupta", "Mehta", "Reddy", "Iyer", "Kulkarni", "Joshi", "Malhotra", "Bansal",
        "Chopra", "Desai", "Kapoor", "Bhat"
    ]

    departments = [
        ("MCA Cybersecurity", "MCY-2026-"),
        ("MCA Data Science", "MDS-2026-"),
        ("MSc Data Science", "MSC-2026-"),
    ]

    sample_students = []
    idx = 0
    for dept_name, prefix in departments:
        for num in range(1, 21):
            reg_no = f"{prefix}{num:03d}"
            fname = first_names[idx % len(first_names)]
            lname = last_names[(idx * 3 + num) % len(last_names)]
            full_name = f"{fname} {lname}"

            cgpa = round(5.90 + ((idx * 17 + num * 7) % 38) * 0.10, 2)
            if cgpa > 9.75:
                cgpa = 9.60

            if num % 7 == 0:
                backlogs = 2
            elif num % 5 == 0:
                backlogs = 1
            elif num % 11 == 0:
                backlogs = 3
            else:
                backlogs = 0

            slug = f"{fname.lower()}-{lname.lower()}-{num:02d}"
            resume_link = (
                f"https://github.com/{slug}/resume" if num % 3 != 0
                else (f"https://drive.google.com/{slug}-cv" if num % 2 == 0 else None)
            )

            sample_students.append((reg_no, full_name, dept_name, cgpa, backlogs, resume_link, "Not Placed"))
            idx += 1

    sample_companies = [
        ("Microsoft", "Security Software Engineer", 18.5, 8.0, 0, "2026-12-05"),
        ("Microsoft", "Data Scientist", 19.0, 8.5, 0, "2026-12-06"),
        ("Google", "Cloud Security Analyst", 22.0, 8.5, 0, "2026-12-08"),
        ("Google", "ML Data Engineer", 24.0, 8.5, 0, "2026-12-09"),
        ("Amazon", "Application Security Engineer", 17.5, 7.5, 0, "2026-12-10"),
        ("Amazon", "Business Intelligence Engineer", 16.0, 7.5, 0, "2026-12-11"),
        ("Palo Alto Networks", "SOC Security Analyst", 15.0, 7.5, 0, "2026-12-12"),
        ("Palo Alto Networks", "Threat Intelligence Engineer", 16.5, 8.0, 0, "2026-12-13"),
        ("CrowdStrike", "Cybersecurity Analyst", 14.5, 7.5, 0, "2026-12-14"),
        ("CrowdStrike", "Malware Research Intern", 13.0, 7.0, 1, "2026-12-15"),
        ("Cisco", "Network Security Engineer", 12.5, 7.0, 0, "2026-12-16"),
        ("Cisco", "Data Analytics Engineer", 12.0, 7.0, 1, "2026-12-17"),
        ("IBM", "Cybersecurity Consultant", 10.5, 7.0, 1, "2026-12-18"),
        ("IBM", "Associate Data Scientist", 11.0, 7.5, 0, "2026-12-19"),
        ("Deloitte", "Cyber Risk Advisory Analyst", 9.5, 7.0, 0, "2026-12-20"),
        ("Deloitte", "Data & Analytics Consultant", 9.0, 7.0, 1, "2026-12-21"),
        ("EY", "Information Security Analyst", 8.5, 6.5, 1, "2026-12-22"),
        ("EY", "Data Science Analyst", 8.8, 7.0, 0, "2026-12-23"),
        ("KPMG", "Cyber Defense Associate", 8.2, 6.5, 1, "2026-12-24"),
        ("KPMG", "Predictive Analytics Associate", 8.5, 6.5, 1, "2026-12-26"),
        ("PwC", "Security Operations Specialist", 9.0, 7.0, 0, "2026-12-27"),
        ("PwC", "AI & Data Analyst", 9.2, 7.0, 0, "2026-12-28"),
        ("Infosys", "Systems Engineer Specialist", 9.5, 7.5, 0, "2026-12-29"),
        ("Infosys", "Cybersecurity Specialist", 8.0, 7.0, 1, "2026-12-30"),
        ("Infosys", "Data Science Engineer", 8.5, 7.0, 1, "2027-01-03"),
        ("TCS", "Digital Ninja Developer", 7.0, 6.5, 1, "2027-01-05"),
        ("TCS", "TCS Prime Data Scientist", 9.0, 7.5, 0, "2027-01-06"),
        ("TCS", "Cyber Security Analyst", 7.2, 6.5, 1, "2027-01-07"),
        ("Wipro", "Project Engineer - Security", 6.5, 6.0, 1, "2027-01-08"),
        ("Wipro", "Data Engineer", 6.8, 6.5, 1, "2027-01-09"),
        ("Cognizant", "Programmer Analyst", 5.5, 6.0, 2, "2027-01-10"),
        ("Cognizant", "GenC Next Data Analyst", 6.75, 6.5, 1, "2027-01-11"),
        ("Accenture", "Security Delivery Associate", 6.5, 6.5, 1, "2027-01-12"),
        ("Accenture", "Data Engineering Associate", 6.8, 6.5, 1, "2027-01-13"),
        ("HCLTech", "Cyber Security Engineer", 6.0, 6.0, 2, "2027-01-14"),
        ("HCLTech", "Python & Data Analyst", 6.2, 6.0, 2, "2027-01-15"),
        ("Capgemini", "SOC Monitoring Analyst", 5.8, 6.0, 2, "2027-01-16"),
        ("Capgemini", "BI & Data Visualization Analyst", 6.2, 6.5, 1, "2027-01-17"),
        ("Tech Mahindra", "Network & Security Trainee", 5.0, 6.0, 2, "2027-01-18"),
        ("Tech Mahindra", "Junior Data Analyst", 5.2, 6.0, 2, "2027-01-19"),
        ("Oracle", "Cloud Security Developer", 14.0, 7.5, 0, "2027-01-20"),
        ("Oracle", "Database & Analytics Engineer", 13.5, 7.5, 0, "2027-01-21"),
        ("SAP Labs", "Security Compliance Developer", 13.0, 7.5, 0, "2027-01-22"),
        ("SAP Labs", "Applied Machine Learning Engineer", 14.5, 8.0, 0, "2027-01-23"),
        ("Flipkart", "Data Scientist - Search & Ranking", 18.0, 8.0, 0, "2027-01-25"),
        ("Flipkart", "Information Security Engineer", 16.5, 7.5, 0, "2027-01-26"),
        ("Razorpay", "Product Security Engineer", 15.5, 7.5, 0, "2027-01-27"),
        ("Razorpay", "Risk & Fraud Data Analyst", 14.0, 7.5, 0, "2027-01-28"),
        ("Zoho", "Security Software Developer", 8.5, 6.5, 1, "2027-01-29"),
        ("Zoho", "Data Analytics Developer", 8.5, 6.5, 1, "2027-01-30"),
        ("Paytm", "SOC & Fraud Analyst", 9.0, 6.5, 1, "2027-02-01"),
        ("Paytm", "Data Science Associate", 10.0, 7.0, 0, "2027-02-02"),
        ("LTIMindtree", "Cloud & Cyber Specialist", 6.5, 6.5, 1, "2027-02-03"),
        ("LTIMindtree", "Data Science Trainee", 6.5, 6.5, 1, "2027-02-04"),
        ("Mu Sigma", "Decision Scientist", 7.5, 6.5, 1, "2027-02-05"),
    ]

    return sample_students, sample_companies


def seed(reset=True):
    database.initialize_database()
    conn = database.get_connection()

    if reset:
        conn.execute("DELETE FROM selections")
        conn.execute("DELETE FROM students")
        conn.execute("DELETE FROM companies")
        conn.commit()

    sample_students, sample_companies = get_demo_records()

    for s in sample_students:
        conn.execute(
            "INSERT OR IGNORE INTO students (reg_no, name, dept, cgpa, backlogs, resume_link, placed_status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            s
        )

    for c in sample_companies:
        cur = conn.execute(
            "SELECT COUNT(*) FROM companies WHERE company_name = ? AND job_role = ?",
            (c[0], c[1])
        )
        if cur.fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO companies (company_name, job_role, package_lpa, min_cgpa, max_backlogs, drive_date) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                c
            )

    conn.commit()

    company_ids = [
        row[0] for row in conn.execute("SELECT company_id FROM companies ORDER BY company_id ASC").fetchall()
    ]

    rounds = [
        "Aptitude & Coding Test",
        "Technical Round 1",
        "Cybersecurity Lab Round",
        "Data Science Case Study",
        "Technical Round 2",
        "Final HR Round"
    ]
    statuses = ["Accepted", "Offered", "Pending", "Rejected", "Pending", "Rejected"]

    pairs = []
    for i in range(55):
        if i < 30:
            stu_idx = i
        else:
            stu_idx = i - 30
        comp_idx = i % len(company_ids)
        pairs.append((sample_students[stu_idx][0], company_ids[comp_idx], i))

    for reg_no, comp_id, i in pairs:
        exists = conn.execute(
            "SELECT COUNT(*) FROM selections WHERE reg_no = ? AND company_id = ?",
            (reg_no, comp_id)
        ).fetchone()[0]
        if exists == 0:
            round_name = rounds[i % len(rounds)]
            offer_status = statuses[i % len(statuses)]
            conn.execute(
                "INSERT INTO selections (reg_no, company_id, round_cleared, offer_status) "
                "VALUES (?, ?, ?, ?)",
                (reg_no, comp_id, round_name, offer_status)
            )

    for s in sample_students:
        reg_no = s[0]
        active = conn.execute(
            "SELECT COUNT(*) FROM selections WHERE reg_no = ? AND offer_status IN ('Offered', 'Accepted')",
            (reg_no,)
        ).fetchone()[0]
        new_status = "Placed" if active > 0 else "Not Placed"
        conn.execute("UPDATE students SET placed_status = ? WHERE reg_no = ?", (new_status, reg_no))

    conn.commit()

    stu_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    comp_count = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    sel_count = conn.execute("SELECT COUNT(*) FROM selections").fetchone()[0]
    database.close_connection(conn)

    print(f"Database seeded: {stu_count} students, {comp_count} companies, {sel_count} selections.")
    return stu_count, comp_count, sel_count


if __name__ == "__main__":
    seed(reset=True)
