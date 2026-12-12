"""
Module 3: Coaching & Class Management Module
Description:
    Assigns coaches to private sessions or group classes (e.g., swimming lessons,
    badminton clinics, yoga, futsal drills, tennis coaching) while tracking coach
    working hours, commission payouts, and full CRUD session lifecycles.
"""
import calendar
import csv
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from Utils import (
    BORDER_GREY,
    CARD_WHITE,
    FONT_BOLD,
    FONT_KPI,
    FONT_SMALL,
    FONT_TITLE,
    HEADER_BG,
    SKY_PRIMARY,
    TEXT_MUTED,
    Tab,
    make_table,
    money,
    parse_id,
    set_choices,
)

SESSION_TYPES = ("Private Session", "Group Class")
MONTH_CHOICES = ("01 - Jan", "02 - Feb", "03 - Mar", "04 - Apr", "05 - May", "06 - Jun",
                 "07 - Jul", "08 - Aug", "09 - Sep", "10 - Oct", "11 - Nov", "12 - Dec")
COACHING_SPORTS = ("Badminton", "Tennis")          # only these two sports are allowed
MAX_COACH_HOURS_PER_DAY = 8                              # one coach cannot work more than this per day

DEFAULT_COACHES = [
    {"id": 1, "name": "Coach Chong Wei", "sport": "Badminton", "rate": 0.60, "hourly_base": 80.0},
    {"id": 5, "name": "Coach Alex Tan", "sport": "Tennis", "rate": 0.60, "hourly_base": 95.0},
]

# Every record in the data file must contain these keys, otherwise the tables would crash
COACH_KEYS = ("id", "name", "sport", "rate", "hourly_base")
SESSION_KEYS = ("id", "title", "type", "sport", "coach_id", "date", "hours", "fee", "commission", "student")

def has_keys(record, keys):
    """Return True if the record is a dictionary that contains every key in keys."""
    if not isinstance(record, dict):
        return False
    for key in keys:
        if key not in record:
            return False
    return True

def format_title(text):
    """Return the title in ALL CAPS (if it was typed in all caps) or with a capital letter on every word."""
    text = " ".join(text.split())            # remove extra spaces between words
    if text.isupper():
        return text
    return " ".join(word.capitalize() for word in text.split())

def is_valid_title(text):
    """A title has 3 - 40 characters : letters, numbers and spaces only, with at least one letter."""
    if len(text) < 3 or len(text) > 40:
        return False
    has_letter = False
    for character in text:
        if not (character.isalnum() or character == " "):
            return False                     # special character found
        if character.isalpha():
            has_letter = True
    return has_letter

def is_valid_date(text):
    """True only for a real date written exactly as YYYY-MM-DD (numbers and two hyphens)."""
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return False
    if not text.replace("-", "").isdigit():
        return False
    if int(text[:4]) < 2000 or int(text[:4]) > 2100:
        return False
    try:
        date.fromisoformat(text)             # rejects dates that do not exist, like 2026-02-30
        return True
    except ValueError:
        return False

def calculate_commission(fee, base_rate, session_type):
    """Compute coach commission using match-case with group-class bonus handling."""
    match session_type:
        case "Group Class":
            # Group classes earn a +5% bonus commission rate (capped at 75%)
            effective_rate = min(0.75, float(base_rate) + 0.05)
        case "Private Session":
            effective_rate = float(base_rate)
        case _:
            effective_rate = float(base_rate)
    return round(float(fee) * effective_rate, 2)

def payment_belongs_to_session(payment, session_id):
    """True if the payment was created for this coaching session (the payment, an adjustment or a refund)."""
    reference = payment.get("reference", "")
    return payment.get("category") == "Coaching" and (
        reference.startswith(f"Session #{session_id} ") or reference == f"Refund Session #{session_id}"
    )

def coach_hours_on_date(sessions, coach_id, day, ignore_id=None):
    """Add up the hours that one coach already works on one day (ignore_id = the session being edited)."""
    total = 0
    for s in sessions:
        if s["coach_id"] == coach_id and s["date"] == day and s["id"] != ignore_id:
            total += int(s["hours"])
    return total

class CoachingTab(Tab):
    """Coaching & Group Class Scheduling, Hours & Commission Tracking tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__editing_session_id = None
        self.title_var = tk.StringVar(value="Badminton Clinic")
        self.type_var = tk.StringVar(value="Group Class")
        self.sport_var = tk.StringVar(value="Badminton")
        self.coach_var = tk.StringVar()
        # Date picker : three drop-downs. The year list has 10 years before and after this year.
        this_year = date.today().year
        self.year_choices = [str(y) for y in range(this_year - 10, this_year + 11)]
        self.year_var = tk.StringVar()
        self.month_var = tk.StringVar()
        self.day_var = tk.StringVar()
        self.hours_var = tk.StringVar(value="2")
        self.fee_var = tk.StringVar(value="160.00")
        self.student_var = tk.StringVar()

        self.search_var = tk.StringVar()
        self.type_filter_var = tk.StringVar(value="All Types")
        self.sport_filter_var = tk.StringVar(value="All Sports")

        self._ensure_coaching_data(store)
        super().__init__(notebook, store, on_refresh, title="  Coaching & Classes")
        self.build_ui()

    @property
    def editing_session_id(self):
        """Return currently edited coaching session ID, or None in create mode."""
        return self.__editing_session_id

    @editing_session_id.setter
    def editing_session_id(self, value):
        """Toggle form submit button caption between Create and Update modes."""
        self.__editing_session_id = value
        if hasattr(self, "save_btn"):
            if value is None:
                self.save_btn.config(text="Assign Session")
            else:
                self.save_btn.config(text=f"Update #{value}")

    def _ensure_coaching_data(self, store):
        """Seed default coaches and sample sessions, and repair old data that has missing fields."""
        # An older version of the program may have saved coaches without a 'sport' key
        coaches = store.data.get("coaches", [])
        coaches_ok = len(coaches) > 0
        for coach in coaches:
            if not has_keys(coach, COACH_KEYS):
                coaches_ok = False
        if not coaches_ok:
            store.data["coaches"] = [dict(c) for c in DEFAULT_COACHES]

        if "coaching_sessions" in store.data:
            # Keep only the sessions that have every field the tables need
            store.data["coaching_sessions"] = [
                s for s in store.data["coaching_sessions"] if has_keys(s, SESSION_KEYS)
            ]
        else:
            store.data["coaching_sessions"] = [
                {
                    "id": 1,
                    "title": "Junior Badminton Clinic",
                    "type": "Group Class",
                    "sport": "Badminton",
                    "coach_id": 1,
                    "date": store.today,
                    "hours": 2,
                    "fee": 160.0,
                    "commission": calculate_commission(160.0, 0.60, "Group Class"),
                    "student": "Group (8 pax)",
                },
                {
                    "id": 2,
                    "title": "Private Tennis Lesson",
                    "type": "Private Session",
                    "sport": "Tennis",
                    "coach_id": 5,
                    "date": store.today,
                    "hours": 1,
                    "fee": 95.0,
                    "commission": calculate_commission(95.0, 0.60, "Private Session"),
                    "student": "Aiman Hakim",
                },
                {
                    "id": 3,
                    "title": "Evening Tennis Clinic",
                    "type": "Group Class",
                    "sport": "Tennis",
                    "coach_id": 5,
                    "date": store.today,
                    "hours": 1,
                    "fee": 95.0,
                    "commission": calculate_commission(95.0, 0.60, "Group Class"),
                    "student": "Group (10 pax)",
                },
            ]
            # Seed matching payments if no Coaching payments exist yet
            has_coaching_pay = any(p.get("category") == "Coaching" for p in store.data.get("payments", []))
            if not has_coaching_pay:
                for s in store.data["coaching_sessions"]:
                    store.add_payment("Coaching", s["fee"], f"Session #{s['id']} ({s['title']})")

        self._remove_old_sports(store)

    def _remove_old_sports(self, store):
        """Keep only the sports in COACHING_SPORTS. Old Swimming / Yoga / Futsal data is deleted."""
        coaches = store.data["coaches"]
        sessions = store.data["coaching_sessions"]

        # 1. The saved sport name 'Table Tennis' becomes 'Tennis' (coaches, sessions, titles and payment notes)
        for coach in coaches:
            if coach["sport"] == "Table Tennis":
                coach["sport"] = "Tennis"
        for s in sessions:
            if s["sport"] == "Table Tennis":
                s["sport"] = "Tennis"
            s["title"] = s["title"].replace("Table Tennis", "Tennis")
        for p in store.data["payments"]:
            if p.get("category") == "Coaching" and "Table Tennis" in p.get("reference", ""):
                p["reference"] = p["reference"].replace("Table Tennis", "Tennis")

        # 2. Delete the coaches who teach another sport
        coaches = [c for c in coaches if c["sport"] in COACHING_SPORTS]

        # 3. Make sure that each of the two sports has at least one coach
        taught = [c["sport"] for c in coaches]
        used_ids = [c["id"] for c in coaches]
        for default in DEFAULT_COACHES:
            if default["sport"] not in taught:
                new_coach = dict(default)
                if new_coach["id"] in used_ids:
                    new_coach["id"] = max(used_ids) + 1
                coaches.append(new_coach)
                used_ids.append(new_coach["id"])
        store.data["coaches"] = coaches

        # 4. Delete the sessions of other sports, together with their payments
        kept = []
        for s in sessions:
            if s["sport"] in COACHING_SPORTS:
                kept.append(s)
            else:
                store.data["payments"] = [p for p in store.data["payments"]
                                          if not payment_belongs_to_session(p, s["id"])]
        sessions = kept

        # 5. A kept session whose coach was deleted gets a coach who teaches the same sport
        coach_for_sport = {}                          # dictionary : sport -> coach
        for c in coaches:
            if c["sport"] not in coach_for_sport:
                coach_for_sport[c["sport"]] = c
        for s in sessions:
            if s["coach_id"] not in used_ids:
                coach = coach_for_sport[s["sport"]]
                s["coach_id"] = coach["id"]
                s["commission"] = calculate_commission(s["fee"], coach["rate"], s["type"])
        store.data["coaching_sessions"] = sessions

    def build_ui(self):
        """Construct the Coaching & Class Management user interface."""
        header = ttk.Frame(self.frame)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Coaching & Class Management", font=FONT_TITLE).pack(side="left")
        ttk.Label(
            header,
            text="Assign private lessons or group classes • Track coach hours & commissions (+5% group bonus)",
            style="Muted.TLabel",
        ).pack(side="right", pady=(6, 0))

        # Top KPI Cards
        kpi_row = ttk.Frame(self.frame)
        kpi_row.pack(fill="x", pady=(0, 10))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1, uniform="ckpi")

        self.kpi_sessions = self._kpi_card(kpi_row, 0, "TOTAL SESSIONS", "0", SKY_PRIMARY, (0, 6))
        self.kpi_hours = self._kpi_card(kpi_row, 1, "COACHING HOURS", "0 hrs", "#10B981", (6, 6))
        self.kpi_fees = self._kpi_card(kpi_row, 2, "GROSS CLASS FEES", "RM 0.00", "#6366F1", (6, 6))
        self.kpi_comm = self._kpi_card(kpi_row, 3, "TOTAL COMMISSIONS", "RM 0.00", "#F59E0B", (6, 0))

        # Session / Class Assignment Form
        form = ttk.LabelFrame(self.frame, text="Assign / Edit Coaching Session or Group Class", padding=10)
        form.pack(fill="x", pady=4)

        ttk.Label(form, text="Class / Session Title", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.title_var, width=22, validate="key",
                  validatecommand=(self.frame.register(self._allow_title), "%P")).grid(row=1, column=0, padx=6, pady=(3, 6))

        ttk.Label(form, text="Session Type", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        tbox = ttk.Combobox(form, textvariable=self.type_var, values=list(SESSION_TYPES), state="readonly", width=15)
        tbox.grid(row=1, column=1, padx=6, pady=(3, 6))
        tbox.bind("<<ComboboxSelected>>", lambda _e: self._update_commission_preview())

        ttk.Label(form, text="Sport / Activity", style="CardBold.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        ttk.Combobox(form, textvariable=self.sport_var, values=list(COACHING_SPORTS), state="readonly", width=12).grid(
            row=1, column=2, padx=6, pady=(3, 6)
        )

        ttk.Label(form, text="Assigned Coach", style="CardBold.TLabel").grid(row=0, column=3, sticky="w", padx=6)
        self.coach_box = ttk.Combobox(form, textvariable=self.coach_var, state="readonly", width=22)
        self.coach_box.grid(row=1, column=3, padx=6, pady=(3, 6))
        self.coach_box.bind("<<ComboboxSelected>>", lambda _e: self._on_coach_changed())

        ttk.Label(form, text="Date (Year - Month - Day)", style="CardBold.TLabel").grid(row=0, column=4, sticky="w", padx=6)
        # Date picker : three read-only drop-downs, so the user can only choose, never type
        date_box = ttk.Frame(form, style="Card.TFrame")
        date_box.grid(row=1, column=4, sticky="w", padx=6, pady=(3, 6))
        self.year_box = ttk.Combobox(date_box, textvariable=self.year_var, values=self.year_choices, state="readonly", width=6)
        self.month_box = ttk.Combobox(date_box, textvariable=self.month_var, values=MONTH_CHOICES, state="readonly", width=8)
        self.day_box = ttk.Combobox(date_box, textvariable=self.day_var, state="readonly", width=4)
        self.year_box.pack(side="left")
        self.month_box.pack(side="left", padx=4)
        self.day_box.pack(side="left")
        ttk.Button(date_box, text="Today", style="Ghost.TButton", width=6,
                   command=lambda: self.set_form_date(self.store.today)).pack(side="left", padx=(6, 0))
        # When the year or month changes, the Day box must show the right number of days
        self.year_box.bind("<<ComboboxSelected>>", lambda _e: self.fix_days())
        self.month_box.bind("<<ComboboxSelected>>", lambda _e: self.fix_days())

        ttk.Label(form, text="Hours", style="CardBold.TLabel").grid(row=2, column=0, sticky="w", padx=6)
        hbox = ttk.Combobox(form, textvariable=self.hours_var, values=["1", "2", "3", "4"], state="readonly", width=10)
        hbox.grid(row=3, column=0, sticky="w", padx=6, pady=(3, 0))
        hbox.bind("<<ComboboxSelected>>", lambda _e: self._auto_estimate_fee())

        ttk.Label(form, text="Session Fee (RM)", style="CardBold.TLabel").grid(row=2, column=1, sticky="w", padx=6)
        # state="readonly" : the fee is calculated by the program (hourly price x hours), nobody can type in it
        fee_entry = ttk.Entry(form, textvariable=self.fee_var, width=15, state="readonly")
        fee_entry.grid(row=3, column=1, padx=6, pady=(3, 0))
        self.fee_var.trace_add("write", lambda *_a: self._update_commission_preview())

        ttk.Label(form, text="Student / Group Note", style="CardBold.TLabel").grid(row=2, column=2, columnspan=2, sticky="w", padx=6)
        self.student_box = ttk.Combobox(form, textvariable=self.student_var, width=36)
        self.student_box.grid(row=3, column=2, columnspan=2, sticky="w", padx=6, pady=(3, 0))

        self.comm_preview_lbl = ttk.Label(
            form,
            text="Coach Comm: RM 0.00",
            style="Card.TLabel",
            font=("Segoe UI", 10, "bold"),
            foreground=SKY_PRIMARY,
        )
        self.comm_preview_lbl.grid(row=2, column=4, sticky="w", padx=6)

        btn_wrap = tk.Frame(form, bg=CARD_WHITE)
        btn_wrap.grid(row=3, column=4, sticky="w", padx=6, pady=(3, 0))
        self.save_btn = ttk.Button(btn_wrap, text="Assign Session", style="Primary.TButton", command=self.save_session)
        self.save_btn.pack(side="left", padx=(0, 6))
        ttk.Button(btn_wrap, text="Reset", style="Ghost.TButton", command=self.reset_form).pack(side="left")

        # Assigned Sessions Filter & Action Bar
        sbar = ttk.Frame(self.frame)
        sbar.pack(fill="x", pady=(10, 4))
        self.session_title_lbl = ttk.Label(sbar, text="Scheduled Sessions & Classes", font=FONT_BOLD)
        self.session_title_lbl.pack(side="left")

        ttk.Label(sbar, text="Search:", font=FONT_BOLD).pack(side="left", padx=(14, 4))
        ttk.Entry(sbar, textvariable=self.search_var, width=16).pack(side="left")
        self.search_var.trace_add("write", lambda *_a: self.refresh_sessions_table())

        ttk.Label(sbar, text="Type:", font=FONT_BOLD).pack(side="left", padx=(8, 4))
        tf = ttk.Combobox(sbar, textvariable=self.type_filter_var, values=["All Types"] + list(SESSION_TYPES), state="readonly", width=14)
        tf.pack(side="left")
        tf.bind("<<ComboboxSelected>>", lambda _e: self.refresh_sessions_table())

        ttk.Label(sbar, text="Sport:", font=FONT_BOLD).pack(side="left", padx=(8, 4))
        sf = ttk.Combobox(sbar, textvariable=self.sport_filter_var, values=["All Sports"] + list(COACHING_SPORTS), state="readonly", width=11)
        sf.pack(side="left")
        sf.bind("<<ComboboxSelected>>", lambda _e: self.refresh_sessions_table())

        ttk.Button(sbar, text="Delete Selected", style="Danger.TButton", command=self.delete_session).pack(side="right")
        ttk.Button(sbar, text="Edit Selected", style="Secondary.TButton", command=self.load_selected_session).pack(side="right", padx=(0, 6))

        self.session_table = make_table(
            self.frame,
            ("ID", "Date", "Title", "Type", "Sport", "Coach", "Hrs", "Fee", "Commission", "Participant"),
            5,
            [50, 95, 170, 115, 90, 150, 50, 90, 95, 130],
        )
        self.session_table.bind("<Double-1>", lambda _e: self.load_selected_session())

        # Coach Hours & Commission Summary Section
        cbar = ttk.Frame(self.frame)
        cbar.pack(fill="x", pady=(10, 4))
        ttk.Label(cbar, text="Coach Working Hours & Commission Summary", font=FONT_BOLD).pack(side="left")
        ttk.Button(cbar, text="Export Payroll CSV", style="Ghost.TButton", command=self.export_coach_csv).pack(side="right")

        self.coach_table = make_table(
            self.frame,
            ("Coach ID", "Coach Name", "Specialty", "Base Rate", "Sessions", "Working Hours", "Total Fees", "Commission Earned"),
            4,
            [80, 185, 110, 90, 85, 120, 120, 145],
        )

        self.set_form_date(self.store.today)        # the date picker starts on today

    def fix_days(self):
        """Fill the Day box with the right number of days for the chosen year and month."""
        year = int(self.year_var.get())
        month = int(self.month_var.get()[:2])
        days_in_month = calendar.monthrange(year, month)[1]         # 28, 29, 30 or 31
        self.day_box["values"] = [f"{d:02d}" for d in range(1, days_in_month + 1)]
        if self.day_var.get() == "" or int(self.day_var.get()) > days_in_month:
            self.day_var.set(f"{days_in_month:02d}")                # e.g. 31 becomes 28 for February

    def get_form_date(self):
        """Return the chosen date as text : YYYY-MM-DD."""
        return f"{self.year_var.get()}-{self.month_var.get()[:2]}-{self.day_var.get()}"

    def set_form_date(self, day_text):
        """Show a date in the three drop-downs. A date that cannot be read is replaced by today."""
        try:
            chosen = date.fromisoformat(day_text)
        except (ValueError, TypeError):
            chosen = date.today()
        if chosen.year < 2000 or chosen.year > 2100:
            chosen = date.today()                                   # such a date cannot be saved
        year_text = f"{chosen.year:04d}"
        if year_text not in self.year_choices:                      # an old record from another year
            self.year_choices.append(year_text)
            self.year_choices.sort()
            self.year_box["values"] = self.year_choices
        self.year_var.set(year_text)
        self.month_var.set(MONTH_CHOICES[chosen.month - 1])
        self.fix_days()
        self.day_var.set(f"{chosen.day:02d}")

    def _allow_title(self, new_text):
        """Called on every key press. %P = the text if the key is accepted. False blocks the key."""
        if len(new_text) > 40:
            return False
        for character in new_text:
            if not (character.isalnum() or character == " "):
                return False                 # no special characters in the title
        return True

    def _kpi_card(self, parent, col, title, val, accent, padx):
        outer = tk.Frame(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1)
        outer.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Frame(outer, bg=accent, width=4).pack(side="left", fill="y")
        body = tk.Frame(outer, bg=CARD_WHITE, padx=12, pady=7)
        body.pack(side="left", fill="both", expand=True)
        tk.Label(body, text=title, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        lbl = tk.Label(body, text=val, bg=CARD_WHITE, fg=HEADER_BG, font=FONT_KPI)
        lbl.pack(anchor="w")
        return lbl

    def _find_coach(self, coach_id):
        for coach in self.store.data["coaches"]:
            if coach["id"] == coach_id:
                return coach
        return self.store.data["coaches"][0]

    def _on_coach_changed(self):
        cid = parse_id(self.coach_var.get())
        coach = self._find_coach(cid)
        self.sport_var.set(coach["sport"])
        self._auto_estimate_fee()

    def _auto_estimate_fee(self):
        try:
            hrs = int(self.hours_var.get())
            coach = self._find_coach(parse_id(self.coach_var.get()))
            est = float(coach["hourly_base"]) * hrs
            self.fee_var.set(f"{est:.2f}")
        except (ValueError, KeyError):
            pass
        self._update_commission_preview()

    def _update_commission_preview(self):
        try:
            fee = float(self.fee_var.get().strip())
            coach = self._find_coach(parse_id(self.coach_var.get()))
            comm = calculate_commission(fee, coach["rate"], self.type_var.get())
            self.comm_preview_lbl.config(text=f"Coach Comm: {money(comm)}")
        except (ValueError, KeyError):
            self.comm_preview_lbl.config(text="Coach Comm: RM 0.00")

    def reset_form(self):
        self.editing_session_id = None
        self.title_var.set("Badminton Clinic")
        self.type_var.set("Group Class")
        self.set_form_date(self.store.today)
        self.hours_var.set("2")
        self.student_var.set("Group (8 pax)")
        self._auto_estimate_fee()

    def load_selected_session(self):
        sel = self.session_table.selection()
        if not sel:
            return self.show_warning("Select a session row first.")
        sid = int(sel[0])
        for s in self.store.data["coaching_sessions"]:
            if s["id"] == sid:
                self.editing_session_id = sid
                coach = self._find_coach(s["coach_id"])
                self.title_var.set(s["title"])
                self.type_var.set(s["type"])
                self.sport_var.set(s["sport"])
                self.coach_var.set(f"{coach['id']} - {coach['name']}")
                self.set_form_date(s["date"])
                self.hours_var.set(str(s["hours"]))
                self.fee_var.set(f"{float(s['fee']):.2f}")
                self.student_var.set(s["student"])
                self._update_commission_preview()
                return

    def save_session(self):
        title = " ".join(self.title_var.get().split())
        stype = self.type_var.get()
        sport = self.sport_var.get()
        day = self.get_form_date()
        student = self.student_var.get().strip() or "Walk-in / Group"

        if not is_valid_title(title):
            return self.show_warning("Title must be 3 - 40 characters, using letters, numbers and spaces only "
                                     "(no special characters).")
        title = format_title(title)          # junior class -> Junior Class, BADMINTON -> BADMINTON
        if not is_valid_date(day):
            return self.show_warning("Please choose a year between 2000 and 2100.")

        try:
            hrs = int(self.hours_var.get())
            fee = round(float(self.fee_var.get().strip()), 2)
            coach_id = parse_id(self.coach_var.get())
        except ValueError:
            return self.show_warning("Hours and Fee must be valid numbers.")

        if hrs <= 0 or not 0 <= fee < float("inf"):
            return self.show_warning("Hours must be positive and Fee cannot be negative.")

        coach = self._find_coach(coach_id)
        fee = round(float(coach["hourly_base"]) * hrs, 2)      # the fee always follows the formula : hourly price x hours

        # A coach can work at most 8 hours per day. Tell the user when the day is full.
        already = coach_hours_on_date(self.store.data["coaching_sessions"], coach["id"], day, self.editing_session_id)
        if already >= MAX_COACH_HOURS_PER_DAY:
            return self.show_info("Coach Fully Booked",
                                  f"{coach['name']} is fully booked on {day}.\n"
                                  f"The maximum is {MAX_COACH_HOURS_PER_DAY} hours per day.")
        if already + hrs > MAX_COACH_HOURS_PER_DAY:
            return self.show_info("Not Enough Hours Left",
                                  f"{coach['name']} already works {already} hour(s) on {day}.\n"
                                  f"Only {MAX_COACH_HOURS_PER_DAY - already} hour(s) are left, "
                                  f"so a {hrs}-hour session does not fit.")

        commission = calculate_commission(fee, coach["rate"], stype)

        if self.editing_session_id is not None:
            sid = self.editing_session_id
            for s in self.store.data["coaching_sessions"]:
                if s["id"] == sid:
                    old_fee = float(s["fee"])
                    diff = round(fee - old_fee, 2)
                    s["title"] = title
                    s["type"] = stype
                    s["sport"] = sport
                    s["coach_id"] = coach["id"]
                    s["date"] = day
                    s["hours"] = hrs
                    s["fee"] = fee
                    s["commission"] = commission
                    s["student"] = student
                    if diff != 0:
                        label = f"Session #{sid} Fee Adj"
                        self.store.add_payment("Coaching", diff, label)
                    break
            self.reset_form()
            self.show_info("Updated", f"Coaching Session #{sid} updated.\nCommission: {money(commission)}")
        else:
            sid = self.store.new_id()
            self.store.data["coaching_sessions"].append({
                "id": sid,
                "title": title,
                "type": stype,
                "sport": sport,
                "coach_id": coach["id"],
                "date": day,
                "hours": hrs,
                "fee": fee,
                "commission": commission,
                "student": student,
            })
            self.store.add_payment("Coaching", fee, f"Session #{sid} ({title})")
            self.reset_form()
            self.show_info("Session Assigned", f"Assigned '{title}' to {coach['name']}.\nFee: {money(fee)} | Comm: {money(commission)}")

        self.on_refresh()

    def delete_session(self):
        sel = self.session_table.selection()
        if not sel:
            return self.show_warning("Select a coaching session to delete.")
        sid = int(sel[0])
        for s in self.store.data["coaching_sessions"]:
            if s["id"] == sid:
                if messagebox.askyesno("Delete Session", f"Cancel session #{sid} ({s['title']}) and refund {money(s['fee'])}?"):
                    self.store.data["coaching_sessions"].remove(s)
                    self.store.add_payment("Coaching", -float(s["fee"]), f"Refund Session #{sid}")
                    if self.editing_session_id == sid:
                        self.reset_form()
                    self.on_refresh()
                return

    def _build_coach_summary_rows(self):
        """Aggregate working hours, gross fees, and commissions per coach."""
        summary = {}
        for c in self.store.data["coaches"]:
            summary[c["id"]] = {
                "id": c["id"],
                "name": c["name"],
                "sport": c["sport"],
                "rate": c["rate"],
                "sessions": 0,
                "hours": 0,
                "fees": 0.0,
                "commission": 0.0,
            }
        # Iterate through sessions with a while loop to accumulate metrics
        sessions = self.store.data["coaching_sessions"]
        idx = 0
        while idx < len(sessions):
            s = sessions[idx]
            cid = s["coach_id"]
            if cid in summary:
                summary[cid]["sessions"] += 1
                summary[cid]["hours"] += int(s["hours"])
                summary[cid]["fees"] += float(s["fee"])
                summary[cid]["commission"] += float(s["commission"])
            idx += 1
        return list(summary.values())

    def export_coach_csv(self):
        """Export coach working hours and commission summary to a CSV report."""
        rows = self._build_coach_summary_rows()
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"coach_payroll_{self.store.today}.csv",
            title="Export Coach Working Hours & Commissions",
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Coach ID", "Coach Name", "Specialty", "Base Rate %", "Sessions", "Working Hours", "Total Fees (RM)", "Commission Earned (RM)"])
                for r in rows:
                    writer.writerow([
                        r["id"],
                        r["name"],
                        r["sport"],
                        f"{int(r['rate'] * 100)}%",
                        r["sessions"],
                        r["hours"],
                        f"{r['fees']:.2f}",
                        f"{r['commission']:.2f}",
                    ])
            self.show_info("Exported", f"Coach payroll report saved to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Unable to save CSV report:\n{exc}")

    def refresh_sessions_table(self):
        self.clear_table(self.session_table)
        kw = self.search_var.get().strip().lower()
        tfilter = self.type_filter_var.get()
        sfilter = self.sport_filter_var.get()

        count = 0
        for s in reversed(self.store.data["coaching_sessions"]):
            if tfilter != "All Types" and s["type"] != tfilter:
                continue
            if sfilter != "All Sports" and s["sport"] != sfilter:
                continue
            coach_name = self._find_coach(s["coach_id"])["name"]
            searchable = f"{s['title']} {coach_name} {s['student']} {s['sport']}".lower()
            if kw and kw not in searchable:
                continue
            tag = "even" if count % 2 == 0 else "odd"
            self.session_table.insert(
                "",
                "end",
                iid=str(s["id"]),
                values=(
                    s["id"],
                    s["date"],
                    s["title"],
                    s["type"],
                    s["sport"],
                    coach_name,
                    f"{s['hours']}h",
                    money(s["fee"]),
                    money(s["commission"]),
                    s["student"],
                ),
                tags=(tag,),
            )
            count += 1
        self.session_title_lbl.config(text=f"Scheduled Sessions & Classes ({count})")

    def refresh_coach_table(self):
        self.clear_table(self.coach_table)
        for idx, r in enumerate(self._build_coach_summary_rows()):
            tag = "even" if idx % 2 == 0 else "odd"
            self.coach_table.insert(
                "",
                "end",
                iid=f"coach_{r['id']}",
                values=(
                    r["id"],
                    r["name"],
                    r["sport"],
                    f"{int(r['rate'] * 100)}%",
                    r["sessions"],
                    f"{r['hours']} hrs",
                    money(r["fees"]),
                    money(r["commission"]),
                ),
                tags=(tag,),
            )

    def refresh(self):
        coach_opts = [f"{c['id']} - {c['name']}" for c in self.store.data["coaches"]]
        set_choices(self.coach_box, coach_opts)

        student_opts = ["Group (6 pax)", "Group (8 pax)", "Group (10 pax)"] + [m["name"] for m in self.store.data["members"]]
        self.student_box["values"] = student_opts
        if not self.student_var.get():
            self.student_var.set(student_opts[0])

        sessions = self.store.data["coaching_sessions"]
        total_hours = sum(int(s["hours"]) for s in sessions)
        total_fees = sum(float(s["fee"]) for s in sessions)
        total_comm = sum(float(s["commission"]) for s in sessions)

        self.kpi_sessions.config(text=str(len(sessions)))
        self.kpi_hours.config(text=f"{total_hours} hrs")
        self.kpi_fees.config(text=money(total_fees))
        self.kpi_comm.config(text=money(total_comm))

        self._update_commission_preview()
        self.refresh_sessions_table()
        self.refresh_coach_table()