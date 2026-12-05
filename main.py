import ctypes
from datetime import date
import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database import initialize_database, get_connection, close_connection, DB_FILE
import students
import companies
import eligibility
import selections
import seed_demo_data


try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


COLORS = {
    "bg": "#EEF2F6",
    "card": "#FFFFFF",
    "card_head": "#E2E8F0",
    "border": "#CBD5E1",
    "header_bg": "#0F172A",
    "header_fg": "#FFFFFF",
    "header_sub": "#CBD5E1",
    "text": "#0F172A",
    "muted": "#475569",
    "primary": "#2563EB",
    "primary_hover": "#1D4ED8",
    "success": "#059669",
    "success_hover": "#047857",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "warning": "#D97706",
    "indigo": "#4F46E5",
    "teal": "#0D9488",
    "tbl_head_bg": "#1E293B",
    "tbl_head_fg": "#FFFFFF",
    "tbl_head_act": "#334155",
    "row_even": "#FFFFFF",
    "row_odd": "#F8FAFC",
    "select_bg": "#DBEAFE",
    "select_fg": "#1E3A8A",
    "info_bg": "#EFF6FF",
    "info_fg": "#1E40AF",
}

FONT_FAMILY = "Segoe UI"


class PlacementTrackerApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("Campus Placement Drive & Student Eligibility Tracker")
        win_w, win_h = 1320, 820
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2 - 20)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(1120, 700)
        self.configure(bg=COLORS["bg"])

        self._setup_styles()

        self.selected_student_reg = None
        self.selected_company_id = None
        self.selected_selection_id = None
        self._sort_state = {}
        self._tree_base_headings = {}

        self._sel_student_map = {}
        self._sel_company_map = {}

        self.summary_var = tk.StringVar(value="")
        self.kpi_vars = {
            "total_students": tk.StringVar(value="0"),
            "placed_students": tk.StringVar(value="0"),
            "unplaced_students": tk.StringVar(value="0"),
            "total_companies": tk.StringVar(value="0"),
            "total_selections": tk.StringVar(value="0"),
        }
        self.kpi_sub_vars = {
            "total_students": tk.StringVar(value="All departments"),
            "placed_students": tk.StringVar(value="0.0% placement rate"),
            "unplaced_students": tk.StringVar(value="Ready for drives"),
            "total_companies": tk.StringVar(value="Registered drives"),
            "total_selections": tk.StringVar(value="Offers & rounds"),
        }

        self._create_header()

        notebook_wrap = tk.Frame(self, bg=COLORS["bg"])
        notebook_wrap.pack(fill="both", expand=True, padx=14, pady=(10, 6))

        self.notebook = ttk.Notebook(notebook_wrap)
        self.notebook.pack(fill="both", expand=True)

        self.tab_dashboard = tk.Frame(self.notebook, bg=COLORS["bg"], padx=10, pady=10)
        self.tab_students = tk.Frame(self.notebook, bg=COLORS["bg"], padx=10, pady=10)
        self.tab_companies = tk.Frame(self.notebook, bg=COLORS["bg"], padx=10, pady=10)
        self.tab_selections = tk.Frame(self.notebook, bg=COLORS["bg"], padx=10, pady=10)

        self.notebook.add(self.tab_dashboard, text="  Placement Drive / Dashboard  ")
        self.notebook.add(self.tab_students, text="  Student Management  ")
        self.notebook.add(self.tab_companies, text="  Company & Drive Management  ")
        self.notebook.add(self.tab_selections, text="  Selection & Offer Management  ")

        self._build_dashboard_tab()
        self._build_student_tab()
        self._build_company_tab()
        self._build_selections_tab()

        self._create_status_bar()

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self.refresh_all()

        self.protocol("WM_DELETE_WINDOW", self._on_exit)


    def _setup_styles(self):
        self.style = ttk.Style(self)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")

        self.style.configure(
            ".",
            font=(FONT_FAMILY, 10),
            background=COLORS["bg"],
            foreground=COLORS["text"],
        )
        self.style.configure("TFrame", background=COLORS["bg"])
        self.style.configure("TLabel", background=COLORS["card"], foreground=COLORS["text"], font=(FONT_FAMILY, 10))

        self.style.configure("TNotebook", background=COLORS["bg"], borderwidth=0, tabmargins=(2, 4, 2, 0))
        self.style.configure(
            "TNotebook.Tab",
            font=(FONT_FAMILY, 10, "bold"),
            padding=(18, 9),
            background="#CBD5E1",
            foreground="#1E293B",
            borderwidth=0,
        )
        self.style.map(
            "TNotebook.Tab",
            background=[("selected", COLORS["card"]), ("active", "#E2E8F0")],
            foreground=[("selected", COLORS["primary"]), ("active", COLORS["text"])],
        )

        self.style.configure(
            "TEntry",
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            lightcolor=COLORS["border"],
            darkcolor=COLORS["border"],
            padding=(7, 5),
        )
        self.style.map(
            "TEntry",
            fieldbackground=[("readonly", "#F1F5F9"), ("disabled", "#F1F5F9")],
            foreground=[("readonly", "#334155")],
        )

        self.style.configure(
            "TCombobox",
            fieldbackground="#FFFFFF",
            background="#E2E8F0",
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            arrowcolor=COLORS["text"],
            padding=(7, 5),
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#FFFFFF"), ("!disabled", "#FFFFFF")],
            selectbackground=[("readonly", "#FFFFFF")],
            selectforeground=[("readonly", COLORS["text"])],
            foreground=[("readonly", COLORS["text"])],
        )

        self.style.configure(
            "TSpinbox",
            fieldbackground="#FFFFFF",
            background="#E2E8F0",
            foreground=COLORS["text"],
            bordercolor=COLORS["border"],
            arrowcolor=COLORS["text"],
            padding=(7, 5),
        )

        self.style.configure(
            "TButton",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(14, 7),
            background="#E2E8F0",
            foreground=COLORS["text"],
            borderwidth=0,
        )
        self.style.map("TButton", background=[("active", "#CBD5E1")])

        self.style.configure(
            "Primary.TButton",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(14, 7),
            background=COLORS["primary"],
            foreground="#FFFFFF",
            borderwidth=0,
        )
        self.style.map("Primary.TButton", background=[("active", COLORS["primary_hover"])])

        self.style.configure(
            "Success.TButton",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(14, 7),
            background=COLORS["success"],
            foreground="#FFFFFF",
            borderwidth=0,
        )
        self.style.map("Success.TButton", background=[("active", COLORS["success_hover"])])

        self.style.configure(
            "Danger.TButton",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(14, 7),
            background=COLORS["danger"],
            foreground="#FFFFFF",
            borderwidth=0,
        )
        self.style.map("Danger.TButton", background=[("active", COLORS["danger_hover"])])

        self.style.configure(
            "HeaderGhost.TButton",
            font=(FONT_FAMILY, 9, "bold"),
            padding=(12, 7),
            background="#1E293B",
            foreground="#F8FAFC",
            borderwidth=1,
        )
        self.style.map("HeaderGhost.TButton", background=[("active", "#334155")])

        self.style.configure(
            "Treeview",
            font=(FONT_FAMILY, 10),
            rowheight=30,
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground=COLORS["text"],
            borderwidth=0,
        )
        self.style.configure(
            "Treeview.Heading",
            font=(FONT_FAMILY, 10, "bold"),
            background=COLORS["tbl_head_bg"],
            foreground=COLORS["tbl_head_fg"],
            padding=(10, 8),
            relief="flat",
            borderwidth=0,
        )
        self.style.map("Treeview.Heading", background=[("active", COLORS["tbl_head_act"])])
        self.style.map(
            "Treeview",
            background=[("selected", COLORS["select_bg"])],
            foreground=[("selected", COLORS["select_fg"])],
        )

    def _make_card(self, parent, title=None, accent_color=None):
        outer = tk.Frame(parent, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        if title:
            hdr = tk.Frame(outer, bg=COLORS["card_head"])
            hdr.pack(fill="x")

            tk.Frame(hdr, bg=accent_color or COLORS["primary"], width=5).pack(side="left", fill="y")

            lbl = tk.Label(
                hdr,
                text=title,
                font=(FONT_FAMILY, 10, "bold"),
                bg=COLORS["card_head"],
                fg=COLORS["text"],
                anchor="w",
                padx=12,
                pady=8,
            )
            lbl.pack(side="left", fill="x", expand=True)
            tk.Frame(outer, bg=COLORS["border"], height=1).pack(fill="x")
            outer._header_label = lbl

        body = tk.Frame(outer, bg=COLORS["card"], padx=14, pady=12)
        body.pack(fill="both", expand=True)
        return outer, body

    def _setup_treeview_tags(self, tree):
        tree.tag_configure("odd", background=COLORS["row_odd"])
        tree.tag_configure("even", background=COLORS["row_even"])
        tree.tag_configure("placed", foreground="#047857", font=(FONT_FAMILY, 10, "bold"))
        tree.tag_configure("accepted", foreground="#047857", font=(FONT_FAMILY, 10, "bold"))
        tree.tag_configure("offered", foreground="#1D4ED8", font=(FONT_FAMILY, 10, "bold"))
        tree.tag_configure("pending", foreground="#B45309", font=(FONT_FAMILY, 10, "bold"))
        tree.tag_configure("rejected", foreground="#B91C1C")

    def _attach_scrollbars(self, container, tree):
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        sb_y = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        sb_x = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)

        tree.grid(row=0, column=0, sticky="nsew")
        sb_y.grid(row=0, column=1, sticky="ns")
        sb_x.grid(row=1, column=0, sticky="ew")

    def _configure_tree_columns(self, tree, headings):
        self._tree_base_headings[id(tree)] = {col: text for col, (text, _, _, _) in headings.items()}
        for col, (text, width, min_w, anchor) in headings.items():
            tree.heading(col, text=text, command=lambda t=tree, c=col: self._sort_treeview(t, c))
            tree.column(col, width=width, minwidth=min_w, anchor=anchor, stretch=True)

    def _sort_treeview(self, tree, col):
        tid = id(tree)
        prev_col, prev_rev = self._sort_state.get(tid, (None, False))
        reverse = (not prev_rev) if prev_col == col else False
        self._sort_state[tid] = (col, reverse)

        items = [(tree.set(k, col), k) for k in tree.get_children("")]

        def sort_key(pair):
            val = pair[0]
            try:
                return (0, float(val))
            except (ValueError, TypeError):
                return (1, str(val).lower())

        items.sort(key=sort_key, reverse=reverse)
        for index, (_, k) in enumerate(items):
            tree.move(k, "", index)

        base_map = self._tree_base_headings.get(tid, {})
        for c, base_text in base_map.items():
            arrow = (" ▼" if reverse else " ▲") if c == col else ""
            tree.heading(c, text=f"{base_text}{arrow}")

    def _create_header(self):
        header = tk.Frame(self, bg=COLORS["header_bg"])
        header.pack(fill="x")

        tk.Frame(header, bg=COLORS["primary"], width=6).pack(side="left", fill="y")

        left = tk.Frame(header, bg=COLORS["header_bg"])
        left.pack(side="left", padx=18, pady=12)

        tk.Label(
            left,
            text="Campus Placement Drive & Student Eligibility Tracker",
            font=(FONT_FAMILY, 16, "bold"),
            bg=COLORS["header_bg"],
            fg=COLORS["header_fg"],
        ).pack(anchor="w")

        tk.Label(
            left,
            text="University Career Guidance & Placement Cell   •   MCA III Semester Mini-Project",
            font=(FONT_FAMILY, 10),
            bg=COLORS["header_bg"],
            fg=COLORS["header_sub"],
        ).pack(anchor="w", pady=(3, 0))

        right = tk.Frame(header, bg=COLORS["header_bg"])
        right.pack(side="right", padx=18, pady=12)

        ttk.Button(
            right,
            text="Load Demo Data (50+)",
            style="Primary.TButton",
            command=self._load_sample_data,
        ).pack(side="right")

        ttk.Button(
            right,
            text="Refresh All",
            style="HeaderGhost.TButton",
            command=self.refresh_all,
        ).pack(side="right", padx=(0, 8))

    def _create_status_bar(self):
        bar = tk.Frame(self, bg="#E2E8F0", highlightbackground=COLORS["border"], highlightthickness=1)
        bar.pack(side="bottom", fill="x")

        self.status_var = tk.StringVar(value=f"Ready  •  Database: {os.path.basename(DB_FILE)}")
        tk.Label(
            bar,
            textvariable=self.status_var,
            font=(FONT_FAMILY, 9),
            bg="#E2E8F0",
            fg=COLORS["text"],
            anchor="w",
            padx=14,
            pady=5,
        ).pack(side="left", fill="x", expand=True)

        tk.Label(
            bar,
            text="SQLite3 Foreign Keys: ON  •  Parameterized SQL",
            font=(FONT_FAMILY, 9, "bold"),
            bg="#E2E8F0",
            fg=COLORS["muted"],
            padx=14,
            pady=5,
        ).pack(side="right")

    def set_status(self, message):
        self.status_var.set(message)


    def _build_dashboard_tab(self):
        tab = self.tab_dashboard

        kpi_row = tk.Frame(tab, bg=COLORS["bg"])
        kpi_row.pack(fill="x", pady=(0, 10))

        kpi_specs = [
            ("total_students", "TOTAL STUDENTS", COLORS["primary"]),
            ("placed_students", "PLACED STUDENTS", COLORS["success"]),
            ("unplaced_students", "ELIGIBLE / UNPLACED", COLORS["warning"]),
            ("total_companies", "PLACEMENT DRIVES", COLORS["indigo"]),
            ("total_selections", "SELECTION RECORDS", COLORS["teal"]),
        ]
        for idx, (key, title, accent) in enumerate(kpi_specs):
            kpi_row.grid_columnconfigure(idx, weight=1)
            card = tk.Frame(
                kpi_row,
                bg=COLORS["card"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
            )
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0))
            tk.Frame(card, bg=accent, height=4).pack(fill="x")

            inner = tk.Frame(card, bg=COLORS["card"], padx=14, pady=8)
            inner.pack(fill="x")

            tk.Label(
                inner,
                text=title,
                font=(FONT_FAMILY, 8, "bold"),
                bg=COLORS["card"],
                fg=COLORS["muted"],
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                inner,
                textvariable=self.kpi_vars[key],
                font=(FONT_FAMILY, 20, "bold"),
                bg=COLORS["card"],
                fg=COLORS["text"],
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

            tk.Label(
                inner,
                textvariable=self.kpi_sub_vars[key],
                font=(FONT_FAMILY, 8),
                bg=COLORS["card"],
                fg=accent,
                anchor="w",
            ).pack(fill="x")

        controls_row = tk.Frame(tab, bg=COLORS["bg"])
        controls_row.pack(fill="x", pady=(0, 10))
        controls_row.grid_columnconfigure(0, weight=3)
        controls_row.grid_columnconfigure(1, weight=2)

        filter_card, filter_body = self._make_card(
            controls_row, "1. Placement Drive & Eligibility Filter", COLORS["primary"]
        )
        filter_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        filter_body.grid_columnconfigure(1, weight=1)
        filter_body.grid_columnconfigure(3, weight=1)

        ttk.Label(filter_body, text="Company Name:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        self.dash_company_var = tk.StringVar()
        self.dash_company_cb = ttk.Combobox(filter_body, textvariable=self.dash_company_var, state="readonly")
        self.dash_company_cb.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=5)
        self.dash_company_cb.bind("<<ComboboxSelected>>", self._on_dash_company_selected)

        ttk.Label(filter_body, text="Job Role:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=5)
        self.dash_role_var = tk.StringVar()
        self.dash_role_cb = ttk.Combobox(filter_body, textvariable=self.dash_role_var, state="readonly")
        self.dash_role_cb.grid(row=0, column=3, sticky="ew", pady=5)
        self.dash_role_cb.bind("<<ComboboxSelected>>", self._on_dash_role_selected)

        ttk.Label(filter_body, text="Min CGPA Cutoff:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        cutoff_wrap = tk.Frame(filter_body, bg=COLORS["card"])
        cutoff_wrap.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=5)

        self.dash_cutoff_var = tk.StringVar(value="0.0")
        self.dash_cutoff_spin = ttk.Spinbox(
            cutoff_wrap,
            from_=0.0,
            to=10.0,
            increment=0.1,
            textvariable=self.dash_cutoff_var,
            width=8,
            command=lambda: self._filter_candidates(silent=True),
        )
        self.dash_cutoff_spin.pack(side="left")
        self.dash_cutoff_spin.bind("<Return>", lambda e: self._filter_candidates(silent=False))

        ttk.Label(filter_body, text="Department:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=5)
        self.dash_dept_var = tk.StringVar(value="All Departments")
        dash_dept_cb = ttk.Combobox(
            filter_body,
            textvariable=self.dash_dept_var,
            values=["All Departments", "MCA Cybersecurity", "MCA Data Science", "MSc Data Science"],
            state="readonly",
        )
        dash_dept_cb.grid(row=1, column=3, sticky="ew", pady=5)
        dash_dept_cb.bind("<<ComboboxSelected>>", lambda e: self._filter_candidates(silent=True))

        bottom_filter = tk.Frame(filter_body, bg=COLORS["card"])
        bottom_filter.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(6, 0))
        bottom_filter.grid_columnconfigure(0, weight=1)

        self.dash_info_lbl = tk.Label(
            bottom_filter,
            text="Select a company and job role to view drive eligibility rules.",
            font=(FONT_FAMILY, 9, "bold"),
            bg=COLORS["info_bg"],
            fg=COLORS["info_fg"],
            anchor="w",
            padx=10,
            pady=7,
        )
        self.dash_info_lbl.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ttk.Button(
            bottom_filter,
            text="Filter Candidates",
            style="Primary.TButton",
            command=self._filter_candidates,
        ).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(bottom_filter, text="Reset Cutoff", command=self._reset_dashboard_filter).grid(row=0, column=2)

        offer_card, offer_body = self._make_card(
            controls_row, "2. Record Placement Offer", COLORS["success"]
        )
        offer_card.grid(row=0, column=1, sticky="nsew")
        offer_body.grid_columnconfigure(1, weight=1)

        ttk.Label(offer_body, text="Selected Student:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        self.dash_selected_stu_lbl = tk.Label(
            offer_body,
            text="None — click a candidate row below",
            font=(FONT_FAMILY, 9, "bold"),
            bg="#F8FAFC",
            fg=COLORS["muted"],
            anchor="w",
            padx=8,
            pady=5,
        )
        self.dash_selected_stu_lbl.grid(row=0, column=1, sticky="ew", pady=5)

        ttk.Label(offer_body, text="Round Cleared:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        self.dash_round_var = tk.StringVar(value="Final Round")
        self.dash_round_entry = ttk.Entry(offer_body, textvariable=self.dash_round_var)
        self.dash_round_entry.grid(row=1, column=1, sticky="ew", pady=5)

        ttk.Button(
            offer_body,
            text="Record Offer",
            style="Success.TButton",
            command=self._record_offer_action,
        ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        list_card, list_body = self._make_card(tab, "Eligible Student Shortlist", COLORS["indigo"])
        list_card.pack(fill="both", expand=True)
        self.dash_list_header = list_card._header_label

        columns = ("reg_no", "name", "dept", "cgpa", "backlogs", "resume_link")
        self.dash_tree = ttk.Treeview(list_body, columns=columns, show="headings")
        self._setup_treeview_tags(self.dash_tree)

        headings = {
            "reg_no": ("Registration No.", 140, 120, "center"),
            "name": ("Student Name", 210, 160, "w"),
            "dept": ("Department", 175, 140, "w"),
            "cgpa": ("CGPA", 80, 70, "center"),
            "backlogs": ("Backlogs", 90, 70, "center"),
            "resume_link": ("Resume Link", 320, 200, "w"),
        }
        self._configure_tree_columns(self.dash_tree, headings)
        self._attach_scrollbars(list_body, self.dash_tree)
        self.dash_tree.bind("<<TreeviewSelect>>", self._on_dash_tree_select)
        self.dash_tree.bind("<Double-1>", lambda e: self.dash_round_entry.focus_set())

    def _reset_dashboard_filter(self):
        self.dash_cutoff_var.set("0.0")
        self.dash_dept_var.set("All Departments")
        self._filter_candidates(silent=True)

    def _on_dash_company_selected(self, event=None):
        comp = self.dash_company_var.get().strip()
        roles = eligibility.get_roles_for_company(comp)
        self.dash_role_cb["values"] = roles
        if roles:
            self.dash_role_cb.current(0)
            self._on_dash_role_selected()
        else:
            self.dash_role_var.set("")
            self.dash_info_lbl.config(text="No roles found for this company.")

    def _on_dash_role_selected(self, event=None):
        comp = self.dash_company_var.get().strip()
        role = self.dash_role_var.get().strip()
        drive = eligibility.get_drive_details(comp, role)
        if drive:
            self.dash_info_lbl.config(
                text=(
                    f"Min CGPA: {drive['min_cgpa']:.2f}   |   "
                    f"Max Backlogs: {drive['max_backlogs']}   |   "
                    f"Package: {drive['package_lpa']:.2f} LPA   |   "
                    f"Date: {drive['drive_date']}"
                )
            )
            self._filter_candidates(silent=True)
        else:
            self.dash_info_lbl.config(text="")

    def _filter_candidates(self, silent=False):
        comp = self.dash_company_var.get().strip()
        role = self.dash_role_var.get().strip()
        if not comp or not role:
            if not silent:
                messagebox.showwarning("Selection Required", "Please select both a Company Name and a Job Role.")
            return

        drive = eligibility.get_drive_details(comp, role)
        if not drive:
            if not silent:
                messagebox.showerror("Error", "Drive details not found.")
            return

        cutoff_str = self.dash_cutoff_var.get().strip()
        ok, students_list, info = eligibility.filter_eligible_students(drive["company_id"], cutoff_str)
        if not ok:
            if not silent:
                messagebox.showwarning("Validation Error", students_list)
            return

        dept_filter = self.dash_dept_var.get()
        if dept_filter and dept_filter != "All Departments":
            students_list = [s for s in students_list if s[2] == dept_filter]

        for item in self.dash_tree.get_children():
            self.dash_tree.delete(item)

        for idx, s in enumerate(students_list):
            tag = "even" if idx % 2 == 0 else "odd"
            display_row = (s[0], s[1], s[2], f"{s[3]:.2f}", s[4], s[5] or "N/A")
            self.dash_tree.insert("", "end", iid=s[0], values=display_row, tags=(tag,))

        count = len(students_list)
        self.dash_list_header.config(
            text=(
                f"Eligible Student Shortlist  —  {count} Candidates  "
                f"(Effective CGPA >= {info['effective_cutoff']:.2f}, Max Backlogs <= {info['max_backlogs']}, {dept_filter})"
            )
        )
        self.dash_selected_stu_lbl.config(
            text="None — click a candidate row below",
            bg="#F8FAFC",
            fg=COLORS["muted"],
        )
        self.set_status(
            f"Filtered {comp} ({role}): {count} eligible candidates | Effective CGPA >= {info['effective_cutoff']:.2f}"
        )

        if count == 0 and not silent:
            messagebox.showinfo("Shortlist Result", "No eligible students found meeting the drive criteria.")

    def _on_dash_tree_select(self, event=None):
        selected = self.dash_tree.selection()
        if selected:
            reg_no = selected[0]
            item = self.dash_tree.item(reg_no, "values")
            self.dash_selected_stu_lbl.config(
                text=f"{reg_no}  —  {item[1]} ({item[2]}, CGPA {item[3]})",
                bg="#ECFDF5",
                fg="#065F46",
            )
        else:
            self.dash_selected_stu_lbl.config(
                text="None — click a candidate row below",
                bg="#F8FAFC",
                fg=COLORS["muted"],
            )

    def _record_offer_action(self):
        selected = self.dash_tree.selection()
        if not selected:
            messagebox.showwarning("No Candidate Selected", "Please select an eligible student from the shortlist table.")
            return

        reg_no = selected[0]
        comp = self.dash_company_var.get().strip()
        role = self.dash_role_var.get().strip()
        if not comp or not role:
            messagebox.showwarning("Drive Required", "Please select a Company Name and Job Role first.")
            return

        drive = eligibility.get_drive_details(comp, role)
        if not drive:
            messagebox.showerror("Error", "Drive record not found.")
            return

        round_cleared = self.dash_round_var.get().strip()
        if not round_cleared:
            messagebox.showwarning("Field Required", "Please enter the Round Cleared (e.g. 'Final Round').")
            return

        confirm = messagebox.askyesno(
            "Confirm Placement Offer",
            f"Record placement offer for:\n\n"
            f"Student: {reg_no}\n"
            f"Company: {comp} - {role}\n"
            f"Round:   {round_cleared}\n\n"
            f"This will mark the student's status as 'Placed'.",
        )
        if not confirm:
            return

        ok, msg, _ = selections.record_selection(
            reg_no=reg_no,
            company_id=drive["company_id"],
            round_cleared=round_cleared,
            offer_status="Offered",
        )
        if ok:
            messagebox.showinfo("Offer Recorded", msg)
            self.set_status(f"Offer recorded for {reg_no} at {comp}.")
            self._filter_candidates(silent=True)
            self._load_student_records()
            self._load_selections_records()
        else:
            messagebox.showerror("Failed to Record Offer", msg)


    def _build_student_tab(self):
        tab = self.tab_students

        form_card, form = self._make_card(tab, "Student Details  •  Add New Student", COLORS["primary"])
        form_card.pack(fill="x", pady=(0, 10))
        self.stu_form_header = form_card._header_label
        for col in (1, 3, 5):
            form.grid_columnconfigure(col, weight=1)

        self.stu_vars = {
            "reg_no": tk.StringVar(),
            "name": tk.StringVar(),
            "dept": tk.StringVar(value="MCA Cybersecurity"),
            "cgpa": tk.StringVar(),
            "backlogs": tk.StringVar(value="0"),
            "resume_link": tk.StringVar(),
            "placed_status": tk.StringVar(value="Not Placed"),
        }

        ttk.Label(form, text="Registration No.:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        self.stu_reg_entry = ttk.Entry(form, textvariable=self.stu_vars["reg_no"])
        self.stu_reg_entry.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Student Name:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.stu_vars["name"]).grid(row=0, column=3, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Department:").grid(row=0, column=4, sticky="w", padx=(0, 8), pady=6)
        self.stu_dept_cb = ttk.Combobox(
            form,
            textvariable=self.stu_vars["dept"],
            values=["MCA Cybersecurity", "MCA Data Science", "MSc Data Science"],
        )
        self.stu_dept_cb.grid(row=0, column=5, sticky="ew", pady=6)

        ttk.Label(form, text="CGPA (0.0 - 10.0):").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.stu_vars["cgpa"]).grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Active Backlogs:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.stu_vars["backlogs"]).grid(row=1, column=3, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Placement Status:").grid(row=1, column=4, sticky="w", padx=(0, 8), pady=6)
        self.stu_status_lbl = tk.Label(
            form,
            textvariable=self.stu_vars["placed_status"],
            font=(FONT_FAMILY, 9, "bold"),
            bg="#EFF6FF",
            fg=COLORS["primary"],
            anchor="center",
            padx=10,
            pady=4,
        )
        self.stu_status_lbl.grid(row=1, column=5, sticky="ew", pady=6)

        ttk.Label(form, text="Resume Link (URL):").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.stu_vars["resume_link"]).grid(
            row=2, column=1, columnspan=5, sticky="ew", pady=6
        )

        action_bar = tk.Frame(form, bg=COLORS["card"])
        action_bar.grid(row=3, column=0, columnspan=6, sticky="ew", pady=(10, 0))

        ttk.Button(action_bar, text="Add Student", style="Success.TButton", command=self._add_student_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Update Student", style="Primary.TButton", command=self._update_student_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Delete Student", style="Danger.TButton", command=self._delete_student_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Clear Fields", command=self._clear_student_form).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Refresh", command=self._load_student_records).pack(side="left")

        search_box = tk.Frame(action_bar, bg=COLORS["card"])
        search_box.pack(side="right")

        ttk.Label(search_box, text="Dept:").pack(side="left", padx=(0, 4))
        self.stu_dept_filter_var = tk.StringVar(value="All Departments")
        dept_filter_cb = ttk.Combobox(
            search_box,
            textvariable=self.stu_dept_filter_var,
            values=["All Departments", "MCA Cybersecurity", "MCA Data Science", "MSc Data Science"],
            state="readonly",
            width=18,
        )
        dept_filter_cb.pack(side="left", padx=(0, 10))
        dept_filter_cb.bind("<<ComboboxSelected>>", lambda e: self._search_students_action())

        ttk.Label(search_box, text="Search:").pack(side="left", padx=(0, 4))
        self.stu_search_var = tk.StringVar()
        stu_search_entry = ttk.Entry(search_box, textvariable=self.stu_search_var, width=20)
        stu_search_entry.pack(side="left", padx=(0, 4))
        stu_search_entry.bind("<KeyRelease>", lambda e: self._search_students_action())
        ttk.Button(search_box, text="Clear", command=self._clear_student_search).pack(side="left")

        tree_card, tree_body = self._make_card(tab, "Registered Students Directory", COLORS["indigo"])
        tree_card.pack(fill="both", expand=True)
        self.stu_list_header = tree_card._header_label

        columns = ("reg_no", "name", "dept", "cgpa", "backlogs", "resume_link", "placed_status")
        self.stu_tree = ttk.Treeview(tree_body, columns=columns, show="headings")
        self._setup_treeview_tags(self.stu_tree)

        headings = {
            "reg_no": ("Reg. Number", 130, 110, "center"),
            "name": ("Full Name", 200, 150, "w"),
            "dept": ("Department", 170, 140, "w"),
            "cgpa": ("CGPA", 75, 65, "center"),
            "backlogs": ("Backlogs", 85, 70, "center"),
            "resume_link": ("Resume Link", 260, 180, "w"),
            "placed_status": ("Placement Status", 135, 110, "center"),
        }
        self._configure_tree_columns(self.stu_tree, headings)
        self._attach_scrollbars(tree_body, self.stu_tree)
        self.stu_tree.bind("<<TreeviewSelect>>", self._on_student_select)

    def _clear_student_search(self):
        self.stu_search_var.set("")
        self.stu_dept_filter_var.set("All Departments")
        self._load_student_records()

    def _clear_student_form(self):
        for k, v in self.stu_vars.items():
            if k == "dept":
                v.set("MCA Cybersecurity")
            elif k == "backlogs":
                v.set("0")
            elif k == "placed_status":
                v.set("Not Placed")
            else:
                v.set("")
        self.selected_student_reg = None
        self.stu_reg_entry.configure(state="normal")
        self.stu_form_header.config(text="Student Details  •  Add New Student")
        self.stu_status_lbl.config(bg="#EFF6FF", fg=COLORS["primary"])

    def _populate_student_tree(self, rows):
        for item in self.stu_tree.get_children():
            self.stu_tree.delete(item)

        for idx, r in enumerate(rows):
            row_tag = "even" if idx % 2 == 0 else "odd"
            status_tag = "placed" if r[6] == "Placed" else row_tag
            display_row = (r[0], r[1], r[2], f"{r[3]:.2f}", r[4], r[5] or "N/A", r[6])
            self.stu_tree.insert("", "end", iid=r[0], values=display_row, tags=(row_tag, status_tag))

        self.stu_list_header.config(text=f"Registered Students Directory  —  {len(rows)} Records")

    def _load_student_records(self):
        rows = students.get_all_students()
        self._populate_student_tree(rows)
        self.set_status(f"Loaded {len(rows)} student records.")
        self._update_dashboard_summary()
        self._refresh_selection_dropdowns()

    def _on_student_select(self, event=None):
        selected = self.stu_tree.selection()
        if not selected:
            return

        reg_no = selected[0]
        row = students.get_student_by_reg_no(reg_no)
        if row:
            self.selected_student_reg = row[0]
            self.stu_reg_entry.configure(state="normal")
            self.stu_vars["reg_no"].set(row[0])
            self.stu_reg_entry.configure(state="readonly")
            self.stu_vars["name"].set(row[1])
            self.stu_vars["dept"].set(row[2])
            self.stu_vars["cgpa"].set(str(row[3]))
            self.stu_vars["backlogs"].set(str(row[4]))
            self.stu_vars["resume_link"].set(row[5] or "")
            self.stu_vars["placed_status"].set(row[6])
            self.stu_form_header.config(
                text=f"Student Details  •  Editing '{row[0]}' (Click 'Clear Fields' to add a new student)"
            )
            if row[6] == "Placed":
                self.stu_status_lbl.config(bg="#ECFDF5", fg="#047857")
            else:
                self.stu_status_lbl.config(bg="#FFFBEB", fg="#B45309")

    def _add_student_action(self):
        ok, msg = students.add_student(
            self.stu_vars["reg_no"].get(),
            self.stu_vars["name"].get(),
            self.stu_vars["dept"].get(),
            self.stu_vars["cgpa"].get(),
            self.stu_vars["backlogs"].get(),
            self.stu_vars["resume_link"].get(),
        )
        if ok:
            messagebox.showinfo("Success", msg)
            self._clear_student_form()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showwarning("Validation Error", msg)

    def _update_student_action(self):
        if not self.selected_student_reg:
            messagebox.showwarning("No Selection", "Please select a student from the table to update.")
            return

        current_reg = self.stu_vars["reg_no"].get().strip()
        if current_reg != self.selected_student_reg:
            messagebox.showwarning(
                "Cannot Modify Key",
                "Registration Number is the Primary Key and cannot be changed.\n"
                "If needed, delete and re-add the student.",
            )
            self.stu_vars["reg_no"].set(self.selected_student_reg)
            return

        ok, msg = students.update_student(
            self.selected_student_reg,
            self.stu_vars["name"].get(),
            self.stu_vars["dept"].get(),
            self.stu_vars["cgpa"].get(),
            self.stu_vars["backlogs"].get(),
            self.stu_vars["resume_link"].get(),
        )
        if ok:
            messagebox.showinfo("Updated", msg)
            self._clear_student_form()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showwarning("Update Error", msg)

    def _delete_student_action(self):
        if not self.selected_student_reg:
            messagebox.showwarning("No Selection", "Please select a student from the table to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete student record '{self.selected_student_reg}'?\n"
            f"This action cannot be undone.",
        )
        if not confirm:
            return

        ok, msg = students.delete_student(self.selected_student_reg)
        if ok:
            messagebox.showinfo("Deleted", msg)
            self._clear_student_form()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showerror("Cannot Delete", msg)

    def _search_students_action(self):
        keyword = self.stu_search_var.get().strip()
        dept_filter = self.stu_dept_filter_var.get()
        results = students.search_students(keyword)
        if dept_filter and dept_filter != "All Departments":
            results = [r for r in results if r[2] == dept_filter]
        self._populate_student_tree(results)


    def _build_company_tab(self):
        tab = self.tab_companies

        form_card, form = self._make_card(tab, "Company & Placement Drive Details  •  Add New Drive", COLORS["primary"])
        form_card.pack(fill="x", pady=(0, 10))
        self.comp_form_header = form_card._header_label
        for col in (1, 3, 5):
            form.grid_columnconfigure(col, weight=1)

        self.comp_vars = {
            "company_name": tk.StringVar(),
            "job_role": tk.StringVar(),
            "package_lpa": tk.StringVar(),
            "min_cgpa": tk.StringVar(),
            "max_backlogs": tk.StringVar(value="0"),
            "drive_date": tk.StringVar(),
        }

        ttk.Label(form, text="Company Name:").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.comp_vars["company_name"]).grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Job Role:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.comp_vars["job_role"]).grid(row=0, column=3, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Package (LPA):").grid(row=0, column=4, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.comp_vars["package_lpa"]).grid(row=0, column=5, sticky="ew", pady=6)

        ttk.Label(form, text="Minimum CGPA:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.comp_vars["min_cgpa"]).grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Max Allowed Backlogs:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.comp_vars["max_backlogs"]).grid(row=1, column=3, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Drive Date (YYYY-MM-DD):").grid(row=1, column=4, sticky="w", padx=(0, 8), pady=6)
        date_wrap = tk.Frame(form, bg=COLORS["card"])
        date_wrap.grid(row=1, column=5, sticky="ew", pady=6)
        date_wrap.grid_columnconfigure(0, weight=1)
        ttk.Entry(date_wrap, textvariable=self.comp_vars["drive_date"]).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(
            date_wrap,
            text="Today",
            command=lambda: self.comp_vars["drive_date"].set(date.today().strftime("%Y-%m-%d")),
        ).grid(row=0, column=1)

        action_bar = tk.Frame(form, bg=COLORS["card"])
        action_bar.grid(row=2, column=0, columnspan=6, sticky="ew", pady=(10, 0))

        ttk.Button(action_bar, text="Add Drive", style="Success.TButton", command=self._add_company_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Update Drive", style="Primary.TButton", command=self._update_company_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Delete Drive", style="Danger.TButton", command=self._delete_company_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Clear Fields", command=self._clear_company_form).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Refresh", command=self._load_company_records).pack(side="left")

        search_box = tk.Frame(action_bar, bg=COLORS["card"])
        search_box.pack(side="right")
        ttk.Label(search_box, text="Search:").pack(side="left", padx=(0, 4))
        self.comp_search_var = tk.StringVar()
        comp_search_entry = ttk.Entry(search_box, textvariable=self.comp_search_var, width=24)
        comp_search_entry.pack(side="left", padx=(0, 4))
        comp_search_entry.bind("<KeyRelease>", lambda e: self._search_companies_action())
        ttk.Button(search_box, text="Clear", command=self._clear_company_search).pack(side="left")

        tree_card, tree_body = self._make_card(tab, "Campus Placement Drives Directory", COLORS["indigo"])
        tree_card.pack(fill="both", expand=True)
        self.comp_list_header = tree_card._header_label

        columns = ("company_id", "company_name", "job_role", "package_lpa", "min_cgpa", "max_backlogs", "drive_date")
        self.comp_tree = ttk.Treeview(tree_body, columns=columns, show="headings")
        self._setup_treeview_tags(self.comp_tree)

        headings = {
            "company_id": ("Drive ID", 85, 70, "center"),
            "company_name": ("Company Name", 200, 150, "w"),
            "job_role": ("Job Role", 250, 180, "w"),
            "package_lpa": ("Package (LPA)", 120, 100, "center"),
            "min_cgpa": ("Min CGPA", 100, 80, "center"),
            "max_backlogs": ("Max Backlogs", 115, 90, "center"),
            "drive_date": ("Drive Date", 125, 100, "center"),
        }
        self._configure_tree_columns(self.comp_tree, headings)
        self._attach_scrollbars(tree_body, self.comp_tree)
        self.comp_tree.bind("<<TreeviewSelect>>", self._on_company_select)

    def _clear_company_search(self):
        self.comp_search_var.set("")
        self._load_company_records()

    def _clear_company_form(self):
        for k, v in self.comp_vars.items():
            v.set("0" if k == "max_backlogs" else "")
        self.selected_company_id = None
        self.comp_form_header.config(text="Company & Placement Drive Details  •  Add New Drive")

    def _populate_company_tree(self, rows):
        for item in self.comp_tree.get_children():
            self.comp_tree.delete(item)

        for idx, r in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            display_row = (r[0], r[1], r[2], f"{r[3]:.2f}", f"{r[4]:.2f}", r[5], r[6])
            self.comp_tree.insert("", "end", iid=str(r[0]), values=display_row, tags=(tag,))

        self.comp_list_header.config(text=f"Campus Placement Drives Directory  —  {len(rows)} Drives")

    def _load_company_records(self):
        rows = companies.get_all_companies()
        self._populate_company_tree(rows)
        self.set_status(f"Loaded {len(rows)} placement drives.")
        self._update_dashboard_summary()
        self._refresh_selection_dropdowns()

    def _on_company_select(self, event=None):
        selected = self.comp_tree.selection()
        if not selected:
            return

        cid = int(selected[0])
        row = companies.get_company_by_id(cid)
        if row:
            self.selected_company_id = row[0]
            self.comp_vars["company_name"].set(row[1])
            self.comp_vars["job_role"].set(row[2])
            self.comp_vars["package_lpa"].set(str(row[3]))
            self.comp_vars["min_cgpa"].set(str(row[4]))
            self.comp_vars["max_backlogs"].set(str(row[5]))
            self.comp_vars["drive_date"].set(row[6])
            self.comp_form_header.config(
                text=f"Company & Placement Drive Details  •  Editing Drive #{row[0]} (Click 'Clear Fields' to add new)"
            )

    def _add_company_action(self):
        ok, msg, _ = companies.add_company(
            self.comp_vars["company_name"].get(),
            self.comp_vars["job_role"].get(),
            self.comp_vars["package_lpa"].get(),
            self.comp_vars["min_cgpa"].get(),
            self.comp_vars["max_backlogs"].get(),
            self.comp_vars["drive_date"].get(),
        )
        if ok:
            messagebox.showinfo("Success", msg)
            self._clear_company_form()
            self._load_company_records()
            self._refresh_dashboard_dropdowns()
        else:
            messagebox.showwarning("Validation Error", msg)

    def _update_company_action(self):
        if not self.selected_company_id:
            messagebox.showwarning("No Selection", "Please select a placement drive from the table to update.")
            return

        ok, msg = companies.update_company(
            self.selected_company_id,
            self.comp_vars["company_name"].get(),
            self.comp_vars["job_role"].get(),
            self.comp_vars["package_lpa"].get(),
            self.comp_vars["min_cgpa"].get(),
            self.comp_vars["max_backlogs"].get(),
            self.comp_vars["drive_date"].get(),
        )
        if ok:
            messagebox.showinfo("Updated", msg)
            self._clear_company_form()
            self._load_company_records()
            self._refresh_dashboard_dropdowns()
        else:
            messagebox.showwarning("Update Error", msg)

    def _delete_company_action(self):
        if not self.selected_company_id:
            messagebox.showwarning("No Selection", "Please select a placement drive from the table to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete Drive ID {self.selected_company_id}?\n"
            f"This operation cannot be undone.",
        )
        if not confirm:
            return

        ok, msg = companies.delete_company(self.selected_company_id)
        if ok:
            messagebox.showinfo("Deleted", msg)
            self._clear_company_form()
            self._load_company_records()
            self._refresh_dashboard_dropdowns()
        else:
            messagebox.showerror("Cannot Delete", msg)

    def _search_companies_action(self):
        keyword = self.comp_search_var.get().strip()
        results = companies.search_companies(keyword)
        self._populate_company_tree(results)


    def _build_selections_tab(self):
        tab = self.tab_selections

        form_card, form = self._make_card(
            tab, "Selection & Job Offer Maintenance  •  Record New or Edit Selected", COLORS["primary"]
        )
        form_card.pack(fill="x", pady=(0, 10))
        self.sel_form_header = form_card._header_label
        for col in (1, 3):
            form.grid_columnconfigure(col, weight=1)

        self.sel_vars = {
            "student_choice": tk.StringVar(),
            "company_choice": tk.StringVar(),
            "round_cleared": tk.StringVar(value="Technical Round"),
            "offer_status": tk.StringVar(value="Offered"),
        }

        ttk.Label(form, text="Student (Reg No - Name):").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=6)
        self.sel_student_cb = ttk.Combobox(form, textvariable=self.sel_vars["student_choice"], state="readonly")
        self.sel_student_cb.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Company & Job Role:").grid(row=0, column=2, sticky="w", padx=(0, 8), pady=6)
        self.sel_company_cb = ttk.Combobox(form, textvariable=self.sel_vars["company_choice"], state="readonly")
        self.sel_company_cb.grid(row=0, column=3, sticky="ew", pady=6)

        ttk.Label(form, text="Round Cleared:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=6)
        ttk.Entry(form, textvariable=self.sel_vars["round_cleared"]).grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        ttk.Label(form, text="Offer Status:").grid(row=1, column=2, sticky="w", padx=(0, 8), pady=6)
        self.sel_status_cb = ttk.Combobox(
            form,
            textvariable=self.sel_vars["offer_status"],
            values=["Pending", "Offered", "Accepted", "Rejected"],
            state="readonly",
        )
        self.sel_status_cb.grid(row=1, column=3, sticky="ew", pady=6)

        action_bar = tk.Frame(form, bg=COLORS["card"])
        action_bar.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(10, 0))

        ttk.Button(action_bar, text="Record Selection", style="Success.TButton", command=self._record_selection_tab4_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Update Selection", style="Primary.TButton", command=self._update_selection_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Delete Selection", style="Danger.TButton", command=self._delete_selection_action).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Clear Fields", command=self._clear_selection_form).pack(side="left", padx=(0, 6))
        ttk.Button(action_bar, text="Refresh", command=self._load_selections_records).pack(side="left")

        filter_box = tk.Frame(action_bar, bg=COLORS["card"])
        filter_box.pack(side="right")

        ttk.Label(filter_box, text="Status:").pack(side="left", padx=(0, 4))
        self.sel_status_filter_var = tk.StringVar(value="All")
        status_filter_cb = ttk.Combobox(
            filter_box,
            textvariable=self.sel_status_filter_var,
            values=["All", "Pending", "Offered", "Accepted", "Rejected"],
            state="readonly",
            width=12,
        )
        status_filter_cb.pack(side="left", padx=(0, 10))
        status_filter_cb.bind("<<ComboboxSelected>>", lambda e: self._filter_selections_view())

        ttk.Label(filter_box, text="Search:").pack(side="left", padx=(0, 4))
        self.sel_search_var = tk.StringVar()
        sel_search_entry = ttk.Entry(filter_box, textvariable=self.sel_search_var, width=20)
        sel_search_entry.pack(side="left", padx=(0, 4))
        sel_search_entry.bind("<KeyRelease>", lambda e: self._filter_selections_view())
        ttk.Button(filter_box, text="Clear", command=self._clear_selections_filter).pack(side="left")

        tree_card, tree_body = self._make_card(tab, "All Recorded Selections & Placement Offers", COLORS["indigo"])
        tree_card.pack(fill="both", expand=True)
        self.sel_list_header = tree_card._header_label

        columns = ("selection_id", "reg_no", "student_name", "company_name", "job_role", "round_cleared", "offer_status")
        self.sel_tree = ttk.Treeview(tree_body, columns=columns, show="headings")
        self._setup_treeview_tags(self.sel_tree)

        headings = {
            "selection_id": ("Sel. ID", 75, 60, "center"),
            "reg_no": ("Reg. Number", 130, 110, "center"),
            "student_name": ("Student Name", 180, 140, "w"),
            "company_name": ("Company Name", 170, 130, "w"),
            "job_role": ("Job Role", 205, 160, "w"),
            "round_cleared": ("Round Cleared", 175, 130, "w"),
            "offer_status": ("Offer Status", 115, 90, "center"),
        }
        self._configure_tree_columns(self.sel_tree, headings)
        self._attach_scrollbars(tree_body, self.sel_tree)
        self.sel_tree.bind("<<TreeviewSelect>>", self._on_selection_select)

    def _refresh_selection_dropdowns(self):
        if not hasattr(self, "sel_student_cb"):
            return
        stu_rows = students.get_all_students()
        self._sel_student_map = {}
        stu_labels = []
        for r in stu_rows:
            label = f"{r[0]} — {r[1]} ({r[2]})"
            stu_labels.append(label)
            self._sel_student_map[label] = r[0]
        self.sel_student_cb["values"] = stu_labels

        comp_rows = companies.get_all_companies()
        self._sel_company_map = {}
        comp_labels = []
        for c in comp_rows:
            label = f"#{c[0]} | {c[1]} — {c[2]}"
            comp_labels.append(label)
            self._sel_company_map[label] = c[0]
        self.sel_company_cb["values"] = comp_labels

    def _clear_selections_filter(self):
        self.sel_search_var.set("")
        self.sel_status_filter_var.set("All")
        self._load_selections_records()

    def _clear_selection_form(self):
        self.sel_vars["student_choice"].set("")
        self.sel_vars["company_choice"].set("")
        self.sel_vars["round_cleared"].set("Technical Round")
        self.sel_vars["offer_status"].set("Offered")
        self.selected_selection_id = None
        self.sel_student_cb.configure(state="readonly")
        self.sel_company_cb.configure(state="readonly")
        self.sel_form_header.config(
            text="Selection & Job Offer Maintenance  •  Record New or Edit Selected"
        )

    def _populate_selections_tree(self, rows):
        for item in self.sel_tree.get_children():
            self.sel_tree.delete(item)

        for idx, r in enumerate(rows):
            row_tag = "even" if idx % 2 == 0 else "odd"
            status_tag = str(r[6]).lower()
            self.sel_tree.insert("", "end", iid=str(r[0]), values=r, tags=(row_tag, status_tag))

        self.sel_list_header.config(text=f"All Recorded Selections & Placement Offers  —  {len(rows)} Records")

    def _load_selections_records(self):
        rows = selections.get_all_selections()
        self._populate_selections_tree(rows)
        self.set_status(f"Loaded {len(rows)} selection/offer records.")
        self._update_dashboard_summary()

    def _filter_selections_view(self):
        rows = selections.get_all_selections()
        status_filter = self.sel_status_filter_var.get()
        keyword = self.sel_search_var.get().strip().lower()

        if status_filter and status_filter != "All":
            rows = [r for r in rows if r[6] == status_filter]
        if keyword:
            rows = [
                r for r in rows
                if keyword in str(r[1]).lower()
                or keyword in str(r[2]).lower()
                or keyword in str(r[3]).lower()
                or keyword in str(r[4]).lower()
                or keyword in str(r[5]).lower()
            ]
        self._populate_selections_tree(rows)

    def _on_selection_select(self, event=None):
        selected = self.sel_tree.selection()
        if not selected:
            return

        sid = int(selected[0])
        row = selections.get_selection_by_id(sid)
        if row:
            self.selected_selection_id = row[0]
            stu_match = next((lbl for lbl, reg in self._sel_student_map.items() if reg == row[1]), f"{row[1]} — {row[2]}")
            comp_match = next((lbl for lbl, cid in self._sel_company_map.items() if cid == row[3]), f"#{row[3]} | {row[4]} — {row[5]}")
            self.sel_vars["student_choice"].set(stu_match)
            self.sel_vars["company_choice"].set(comp_match)
            self.sel_student_cb.configure(state="disabled")
            self.sel_company_cb.configure(state="disabled")
            self.sel_vars["round_cleared"].set(row[6])
            self.sel_vars["offer_status"].set(row[7])
            self.sel_form_header.config(
                text=f"Selection & Job Offer Maintenance  •  Editing Selection #{row[0]} (Click 'Clear Fields' to add new)"
            )

    def _record_selection_tab4_action(self):
        if self.selected_selection_id is not None:
            messagebox.showinfo(
                "Editing Existing Record",
                "You currently have an existing selection selected.\n"
                "Click 'Clear Fields' first to record a new selection, or click 'Update Selection' to save changes.",
            )
            return

        stu_label = self.sel_vars["student_choice"].get().strip()
        comp_label = self.sel_vars["company_choice"].get().strip()
        reg_no = self._sel_student_map.get(stu_label)
        company_id = self._sel_company_map.get(comp_label)

        if not reg_no or not company_id:
            messagebox.showwarning("Selection Required", "Please select both a Student and a Company Drive.")
            return

        round_text = self.sel_vars["round_cleared"].get().strip()
        status_text = self.sel_vars["offer_status"].get().strip()

        ok, msg, _ = selections.record_selection(reg_no, company_id, round_text, status_text)
        if ok:
            messagebox.showinfo("Selection Recorded", msg)
            self._clear_selection_form()
            self._load_selections_records()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showwarning("Could Not Record", msg)

    def _update_selection_action(self):
        if not self.selected_selection_id:
            messagebox.showwarning("No Selection", "Please select a record from the table to update.")
            return

        round_text = self.sel_vars["round_cleared"].get().strip()
        status_text = self.sel_vars["offer_status"].get().strip()

        ok, msg = selections.update_selection(self.selected_selection_id, round_text, status_text)
        if ok:
            messagebox.showinfo("Updated", msg)
            self._clear_selection_form()
            self._load_selections_records()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showwarning("Update Error", msg)

    def _delete_selection_action(self):
        if not self.selected_selection_id:
            messagebox.showwarning("No Selection", "Please select a record from the table to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete Selection ID {self.selected_selection_id}?\n"
            f"The candidate's placement status will be automatically recalculated.",
        )
        if not confirm:
            return

        ok, msg = selections.delete_selection(self.selected_selection_id)
        if ok:
            messagebox.showinfo("Deleted", msg)
            self._clear_selection_form()
            self._load_selections_records()
            self._load_student_records()
            self._filter_candidates(silent=True)
        else:
            messagebox.showerror("Delete Error", msg)


    def _refresh_dashboard_dropdowns(self):
        names = eligibility.get_distinct_company_names()
        self.dash_company_cb["values"] = names
        if names:
            if not self.dash_company_var.get() or self.dash_company_var.get() not in names:
                self.dash_company_cb.current(0)
            self._on_dash_company_selected()
        else:
            self.dash_company_var.set("")
            self.dash_role_cb["values"] = []
            self.dash_role_var.set("")
            self.dash_info_lbl.config(text="No placement drives registered yet.")

    def _update_dashboard_summary(self):
        conn = get_connection()
        try:
            total_stu = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            placed_stu = conn.execute("SELECT COUNT(*) FROM students WHERE placed_status = 'Placed'").fetchone()[0]
            unplaced_stu = total_stu - placed_stu
            total_comp = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
            total_sel = conn.execute("SELECT COUNT(*) FROM selections").fetchone()[0]
            accepted_cnt = conn.execute("SELECT COUNT(*) FROM selections WHERE offer_status = 'Accepted'").fetchone()[0]
            offered_cnt = conn.execute("SELECT COUNT(*) FROM selections WHERE offer_status = 'Offered'").fetchone()[0]
            avg_pkg = conn.execute("SELECT COALESCE(AVG(package_lpa), 0) FROM companies").fetchone()[0]
            dept_cnt = conn.execute("SELECT COUNT(DISTINCT dept) FROM students").fetchone()[0]

            pct = (placed_stu / total_stu * 100.0) if total_stu > 0 else 0.0

            self.kpi_vars["total_students"].set(str(total_stu))
            self.kpi_vars["placed_students"].set(str(placed_stu))
            self.kpi_vars["unplaced_students"].set(str(unplaced_stu))
            self.kpi_vars["total_companies"].set(str(total_comp))
            self.kpi_vars["total_selections"].set(str(total_sel))

            self.kpi_sub_vars["total_students"].set(f"Across {dept_cnt} department(s)")
            self.kpi_sub_vars["placed_students"].set(f"{pct:.1f}% placement rate")
            self.kpi_sub_vars["unplaced_students"].set("Available for shortlisting")
            self.kpi_sub_vars["total_companies"].set(f"Avg package: {avg_pkg:.1f} LPA")
            self.kpi_sub_vars["total_selections"].set(f"{accepted_cnt} accepted • {offered_cnt} offered")

            self.summary_var.set(
                f"Total Students: {total_stu}   |   Placed: {placed_stu}   |   "
                f"Not Placed: {unplaced_stu}   |   Placement Drives: {total_comp}   |   "
                f"Selection Records: {total_sel}"
            )
        except sqlite3.Error:
            self.summary_var.set("Summary unavailable")
        finally:
            close_connection(conn)

    def refresh_all(self):
        self._update_dashboard_summary()
        self._refresh_dashboard_dropdowns()
        self._load_student_records()
        self._load_company_records()
        self._load_selections_records()
        self._refresh_selection_dropdowns()

    def _on_tab_changed(self, event=None):
        tab_idx = self.notebook.index(self.notebook.select())
        if tab_idx == 0:
            self._update_dashboard_summary()
            self._refresh_dashboard_dropdowns()
        elif tab_idx == 1:
            self._load_student_records()
        elif tab_idx == 2:
            self._load_company_records()
        elif tab_idx == 3:
            self._refresh_selection_dropdowns()
            self._load_selections_records()

    def _load_sample_data(self):
        confirm = messagebox.askyesno(
            "Load Demonstration Data",
            "This will populate the database with 60 students (MCA Cybersecurity,\n"
            "MCA Data Science, MSc Data Science), 55 company drives, and 55 selection\n"
            "records for demonstration purposes.\n\nContinue?",
        )
        if not confirm:
            return

        try:
            stu_c, comp_c, sel_c = seed_demo_data.seed(reset=False)
            messagebox.showinfo(
                "Data Loaded",
                f"Demonstration data loaded successfully!\n\n"
                f"Current Database Totals:\n"
                f"• Students: {stu_c}\n"
                f"• Companies: {comp_c}\n"
                f"• Selections: {sel_c}",
            )
            self.refresh_all()
        except sqlite3.Error as e:
            messagebox.showerror("Error", f"Failed to load sample data: {e}")

    def _on_exit(self):
        self.destroy()


def main():
    initialize_database()
    app = PlacementTrackerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
