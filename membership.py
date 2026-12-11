"""
Module 2: Membership Registration Module
Description:
    Manages public member registration across Annual, Monthly, Pay-As-You-Go,
    VIP, Youth, Senior, and Family plans with full CRUD lifecycle (Register,
    Search/View, Renew/Update, Remove) and KPI tracking.

Validation rules:
    - Name    : 2-50 characters, starts with a letter, letters/spaces/. ' / - only,
                no repeated symbols (e.g. "--"), every word must contain a letter
    - Phone   : Malaysian format, ASCII digits only,
                mobile 01X-XXXXXXX (11 digits only for 011 / 015),
                landline 03-09 area code, no duplicate phone numbers between members
    - DOB     : required, real date in YYYY-MM-DD, not in the future, age 5-100
    - Plan    : Youth only for under 18, Senior only for 60 and above
                (checked when registering, changing plan, or renewing)
    - Change  : switching plan refunds the unused days of the old plan
    - Renew   : no renewal for Pay-As-You-Go, only within the last 7 days
                or after expiry, age eligibility re-checked
    - Delete  : blocked while the member still has upcoming court bookings
                or recorded matches in Player Rankings
"""
import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk

from Utils import (
    BORDER_GREY,
    CARD_WHITE,
    FONT_BOLD,
    FONT_KPI,
    FONT_TITLE,
    HEADER_BG,
    PLANS,
    SKY_PRIMARY,
    TEXT_MUTED,
    Tab,
    make_table,
    money,
)

PREMIUM_PLANS = {"VIP", "Annual"}

# ---------------------------------------------------------------- Validation Rules

NAME_MIN_LEN = 2
NAME_MAX_LEN = 50
NAME_SYMBOLS = " .'/-"      # e.g. "Ali bin Abu", "Ravi a/l Kumar", "O'Neil"
NAME_PUNCT = ".'/-"
PHONE_MAX_LEN = 14          # longest input incl. dashes/spaces, e.g. "011-2345 6789"
ASCII_DIGITS = "0123456789"
LONG_MOBILE_PREFIXES = ("011", "015")   # only these mobile prefixes have 11 digits
MIN_AGE = 5
MAX_AGE = 100
YOUTH_MAX_AGE = 17          # Youth plan: under 18
SENIOR_MIN_AGE = 60         # Senior plan: 60 and above
RENEW_WINDOW_DAYS = 7       # renewal opens 7 days before expiry


def compute_expiry(plan_name, start_day_iso):
    """Calculate membership expiry ISO date based on selected plan duration."""
    days = PLANS.get(plan_name, [0, 0, 0])[2]
    match days:
        case 0:
            return "-"
        case _:
            base = date.fromisoformat(start_day_iso)
            return str(base + timedelta(days=days))


def calc_age(dob, today):
    """Return age in full years on the given day."""
    years = today.year - dob.year
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


def percent(rate):
    """Turn a discount rate like 0.15 into 15 without float rounding errors."""
    return round(float(rate) * 100)


def field(member, key, default=""):
    """Read a member field as text, even if the JSON record is missing it or holds None/int."""
    value = member.get(key)
    return default if value is None else str(value)


def parse_iso(text):
    """Return a date from YYYY-MM-DD text, or None if the text is not a valid date."""
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


def is_active(member, today_iso):
    """A member is active if on Pay-As-You-Go ('-') or the expiry date has not passed.
    Missing or broken expiry dates are treated as expired instead of crashing."""
    expires = field(member, "expires", "")
    if expires == "-":
        return True
    exp_day = parse_iso(expires)
    return exp_day is not None and str(exp_day) >= today_iso


def digits_only(text):
    return str(text).replace("-", "").replace(" ", "")


def validate_name(raw):
    """Return (clean_name, error). error is '' when the name is valid."""
    name = " ".join(raw.split())  # trim and collapse repeated spaces
    if not name:
        return name, "Full name is required."
    if not NAME_MIN_LEN <= len(name) <= NAME_MAX_LEN:
        return name, f"Full name must be {NAME_MIN_LEN}-{NAME_MAX_LEN} characters long."
    if not name[0].isalpha():
        return name, "Full name must start with a letter."
    for ch in name:
        if not (ch.isalpha() or ch in NAME_SYMBOLS):
            return name, f"Full name contains an invalid character '{ch}'. Only letters, spaces and . ' / - are allowed."
    for prev, ch in zip(name, name[1:]):
        if prev in NAME_PUNCT and ch in NAME_PUNCT:
            return name, f"Full name cannot contain repeated symbols like '{prev}{ch}'."
    for word in name.split(" "):
        if not any(ch.isalpha() for ch in word):
            return name, f"'{word}' in the name has no letters."
    if sum(1 for ch in name if ch.isalpha()) < 2:
        return name, "Full name must contain at least 2 letters."
    return name, ""


def validate_phone(raw):
    """Return (formatted_phone, error). Accepts Malaysian mobile and landline numbers."""
    digits = digits_only(raw)
    if not digits:
        return "", "Phone number is required."
    # str.isdigit() also accepts full-width '１' and superscript '²', so check ASCII digits directly
    if any(ch not in ASCII_DIGITS for ch in digits):
        return raw.strip(), "Phone number may only contain the digits 0-9, spaces and '-' (switch off full-width input)."
    if not digits.startswith("0"):
        return digits, "Phone number must start with 0 (e.g. 012-3456789)."
    if digits.startswith("01"):
        if len(digits) == 11 and not digits.startswith(LONG_MOBILE_PREFIXES):
            return digits, "Only 011 and 015 mobile numbers have 11 digits (e.g. 011-23456789)."
        if not 10 <= len(digits) <= 11:
            return digits, "Mobile number must have 10-11 digits (e.g. 012-3456789 or 011-23456789)."
        return f"{digits[:3]}-{digits[3:]}", ""
    if digits[1] not in "3456789":
        return digits, "Landline area code must be 03-09 (e.g. 03-12345678)."
    if not 9 <= len(digits) <= 10:
        return digits, "Landline number must have 9-10 digits (e.g. 03-12345678)."
    return f"{digits[:2]}-{digits[2:]}", ""


def validate_dob(raw, today):
    """Return (dob_date or None, error)."""
    text = raw.strip()
    if not text:
        return None, "Date of birth is required."
    if len(text) != 10 or text[4] != "-" or text[7] != "-":
        return None, "Date of birth must follow YYYY-MM-DD format (e.g. 2002-05-18)."
    if any(ch not in ASCII_DIGITS for ch in text[:4] + text[5:7] + text[8:]):
        return None, "Date of birth may only use the digits 0-9."
    dob = parse_iso(text)
    if dob is None:
        return None, f"'{text}' is not a real calendar date."
    if dob > today:
        return None, "Date of birth cannot be in the future."
    age = calc_age(dob, today)
    if age < MIN_AGE:
        return None, f"Member must be at least {MIN_AGE} years old (current age: {age})."
    if age > MAX_AGE:
        return None, f"Age {age} is not realistic. Please check the year of birth."
    return dob, ""


def plan_eligibility_error(plan, age):
    """Return an error if the member's age does not qualify for the plan."""
    match plan:
        case "Youth" if age > YOUTH_MAX_AGE:
            return f"Youth plan is only for members under {YOUTH_MAX_AGE + 1} (member is {age})."
        case "Senior" if age < SENIOR_MIN_AGE:
            return f"Senior plan is only for members aged {SENIOR_MIN_AGE} and above (member is {age})."
        case _:
            return ""


class MembershipTab(Tab):
    """Membership Registration & Plan Lifecycle Management tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__editing_member_id = None
        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.dob_var = tk.StringVar()
        self.plan_var = tk.StringVar(value="Monthly")
        self.search_var = tk.StringVar()
        self.plan_filter_var = tk.StringVar(value="All Plans")

        super().__init__(notebook, store, on_refresh, title="  Membership")
        self.build_ui()

    @property
    def editing_member_id(self):
        """Return currently edited member ID, or None in registration mode."""
        return self.__editing_member_id

    @editing_member_id.setter
    def editing_member_id(self, value):
        self.__editing_member_id = value
        if hasattr(self, "save_btn"):
            self.save_btn.config(text="Register Member" if value is None else f"Update #{value}")

    # ------------------------------------------------- Live keystroke filters
    # %d = action ("0" delete, "1" insert), %S = text being inserted, %P = text after the change.
    # Only the newly typed characters are checked, so old records that break the rules
    # (e.g. a name "312321321") can still be corrected one key at a time.

    @staticmethod
    def _allow_name_input(action, new_text, result):
        """Block digits and symbols while typing the name."""
        if action == "0":
            return True
        return len(result) <= NAME_MAX_LEN and all(ch.isalpha() or ch in NAME_SYMBOLS for ch in new_text)

    @staticmethod
    def _allow_phone_input(action, new_text, result):
        """Allow only digits 0-9, '-' and spaces while typing the phone."""
        if action == "0":
            return True
        return len(result) <= PHONE_MAX_LEN and all(ch in ASCII_DIGITS or ch in "- " for ch in new_text)

    @staticmethod
    def _allow_dob_input(action, new_text, result):
        """Allow only digits 0-9 and '-' while typing the DOB."""
        if action == "0":
            return True
        return len(result) <= 10 and all(ch in ASCII_DIGITS or ch == "-" for ch in new_text)

    # ------------------------------------------------- UI

    def build_ui(self):
        """Construct the Membership Registration UI."""
        header = ttk.Frame(self.frame)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Membership Registration & Management", font=FONT_TITLE).pack(side="left")
        ttk.Label(
            header,
            text="Plans: Annual (20%) • Monthly (10%) • VIP (25%) • Youth/Senior/Family (15%) • Pay-As-You-Go (0%)",
            style="Muted.TLabel",
        ).pack(side="right", pady=(6, 0))

        kpi_row = ttk.Frame(self.frame)
        kpi_row.pack(fill="x", pady=(0, 10))
        for i in range(3):
            kpi_row.columnconfigure(i, weight=1, uniform="mkpi")

        self.kpi_total = self._kpi_card(kpi_row, 0, "TOTAL MEMBERS", "0", SKY_PRIMARY, (0, 6))
        self.kpi_active = self._kpi_card(kpi_row, 1, "ACTIVE PLANS", "0", "#10B981", (6, 6))
        self.kpi_vip = self._kpi_card(kpi_row, 2, "VIP / ANNUAL MEMBERS", "0", "#6366F1", (6, 0))

        form = ttk.LabelFrame(self.frame, text="Member Registration / Update", padding=12)
        form.pack(fill="x", pady=4)

        vcmd_name = (self.frame.register(self._allow_name_input), "%d", "%S", "%P")
        vcmd_phone = (self.frame.register(self._allow_phone_input), "%d", "%S", "%P")
        vcmd_dob = (self.frame.register(self._allow_dob_input), "%d", "%S", "%P")

        ttk.Label(form, text="Full Name", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        self.name_entry = ttk.Entry(form, textvariable=self.name_var, width=22, validate="key", validatecommand=vcmd_name)
        self.name_entry.grid(row=1, column=0, padx=6, pady=(3, 0))

        ttk.Label(form, text="Phone Number", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        self.phone_entry = ttk.Entry(form, textvariable=self.phone_var, width=16, validate="key", validatecommand=vcmd_phone)
        self.phone_entry.grid(row=1, column=1, padx=6, pady=(3, 0))

        ttk.Label(form, text="DOB (YYYY-MM-DD)", style="CardBold.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        self.dob_entry = ttk.Entry(form, textvariable=self.dob_var, width=14, validate="key", validatecommand=vcmd_dob)
        self.dob_entry.grid(row=1, column=2, padx=6, pady=(3, 0))

        ttk.Label(form, text="Membership Plan", style="CardBold.TLabel").grid(row=0, column=3, sticky="w", padx=6)
        self.plan_box = ttk.Combobox(form, textvariable=self.plan_var, values=list(PLANS.keys()), state="readonly", width=16)
        self.plan_box.grid(row=1, column=3, padx=6, pady=(3, 0))
        self.plan_box.bind("<<ComboboxSelected>>", lambda _e: self._update_fee_preview())

        self.fee_lbl = ttk.Label(form, text="Fee: RM 60.00", style="Card.TLabel", font=("Segoe UI", 11, "bold"), foreground=SKY_PRIMARY)
        self.fee_lbl.grid(row=1, column=4, padx=14)

        self.save_btn = ttk.Button(form, text="Register Member", style="Primary.TButton", command=self.save_member)
        self.save_btn.grid(row=1, column=5, padx=4)

        self.reset_btn = ttk.Button(form, text="Reset", style="Ghost.TButton", command=self.reset_form)
        self.reset_btn.grid(row=1, column=6, padx=4)

        ttk.Label(
            form,
            text=f"Phone: 01X-XXXXXXX or 03-XXXXXXXX  •  Age {MIN_AGE}-{MAX_AGE}  •  "
                 f"Youth: under {YOUTH_MAX_AGE + 1}  •  Senior: {SENIOR_MIN_AGE}+  •  "
                 f"Renewal opens {RENEW_WINDOW_DAYS} days before expiry",
            style="CardMuted.TLabel",
        ).grid(row=2, column=0, columnspan=7, sticky="w", padx=6, pady=(8, 0))

        bar = ttk.Frame(self.frame)
        bar.pack(fill="x", pady=(12, 6))
        self.table_title = ttk.Label(bar, text="Registered Members", font=FONT_BOLD)
        self.table_title.pack(side="left")

        ttk.Label(bar, text="Search:", font=FONT_BOLD).pack(side="left", padx=(16, 4))
        ttk.Entry(bar, textvariable=self.search_var, width=18).pack(side="left")
        self.search_var.trace_add("write", lambda *_a: self.refresh_table())

        ttk.Label(bar, text="Plan:", font=FONT_BOLD).pack(side="left", padx=(10, 4))
        pfilter = ttk.Combobox(bar, textvariable=self.plan_filter_var, values=["All Plans"] + list(PLANS.keys()), state="readonly", width=15)
        pfilter.pack(side="left")
        pfilter.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())

        ttk.Button(bar, text="Delete Member", style="Danger.TButton", command=self.delete_member).pack(side="right")
        ttk.Button(bar, text="Renew Plan", style="Secondary.TButton", command=self.renew_selected).pack(side="right", padx=(0, 6))
        ttk.Button(bar, text="Edit Selected", style="Secondary.TButton", command=self.load_selected).pack(side="right", padx=(0, 6))

        self.member_table = make_table(
            self.frame,
            ("ID", "Name", "Phone", "DOB", "Plan", "Discount", "Expires", "Status"),
            10,
            [60, 190, 130, 110, 130, 90, 110, 95],
        )
        self.member_table.bind("<Double-1>", lambda _e: self.load_selected())

    def _kpi_card(self, parent, col, title, val, accent, padx):
        outer = tk.Frame(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1)
        outer.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Frame(outer, bg=accent, width=4).pack(side="left", fill="y")
        body = tk.Frame(outer, bg=CARD_WHITE, padx=12, pady=8)
        body.pack(side="left", fill="both", expand=True)
        tk.Label(body, text=title, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        lbl = tk.Label(body, text=val, bg=CARD_WHITE, fg=HEADER_BG, font=FONT_KPI)
        lbl.pack(anchor="w")
        return lbl

    def _update_fee_preview(self):
        fee, disc, _ = PLANS.get(self.plan_var.get(), [0, 0, 0])
        self.fee_lbl.config(text=f"Fee: {money(fee)} ({percent(disc)}% off)")

    # ------------------------------------------------- Lookup helpers

    def _today(self):
        return date.fromisoformat(self.store.today)

    def _find_member(self, mid):
        for m in self.store.data["members"]:
            if m.get("id") == mid:
                return m
        return None

    def _selected_member(self, action_text):
        """Return the selected member dict, or None after warning the user."""
        sel = self.member_table.selection()
        if not sel:
            self.show_warning(f"Select a member row to {action_text}.")
            return None
        try:
            mid = int(sel[0])
        except ValueError:
            self.show_warning("This row has an invalid member ID.")
            return None
        member = self._find_member(mid)
        if member is None:
            self.show_warning("This member no longer exists. Please refresh and try again.")
        return member

    def _phone_taken(self, phone, ignore_id=None):
        """Check whether another member already uses this phone number."""
        target = digits_only(phone)
        for m in self.store.data["members"]:
            if m.get("id") != ignore_id and digits_only(field(m, "phone")) == target:
                return True
        return False

    def _upcoming_bookings(self, mid):
        """Return the member's court bookings from today onwards."""
        return [
            b for b in self.store.data.get("bookings", [])
            if b.get("member") == mid and field(b, "date") >= self.store.today
        ]

    def _match_count(self, mid):
        """Count recorded matches in Player Rankings that involve this member."""
        return sum(
            1 for mt in self.store.data.get("matches", [])
            if mid in (mt.get("player_a"), mt.get("player_b"))
        )

    def _unused_credit(self, m):
        """Refund value of the unused days left on the member's current paid plan."""
        plan = field(m, "plan")
        if plan not in PLANS:
            return 0.0
        fee, _, plan_days = PLANS[plan]
        exp_day = parse_iso(field(m, "expires"))
        if plan_days == 0 or exp_day is None:
            return 0.0
        days_left = (exp_day - self._today()).days
        if days_left <= 0:
            return 0.0
        return round(fee * days_left / plan_days, 2)

    def _reselect(self, mid):
        """Keep the same member highlighted after the table is rebuilt."""
        if self.member_table.exists(str(mid)):
            self.member_table.selection_set(str(mid))
            self.member_table.see(str(mid))

    # ------------------------------------------------- Actions

    def reset_form(self):
        self.editing_member_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.dob_var.set("")
        self.plan_var.set("Monthly")
        self._update_fee_preview()

    def load_selected(self):
        m = self._selected_member("edit")
        if m is None:
            return
        self.editing_member_id = m["id"]
        self.name_var.set(field(m, "name"))
        self.phone_var.set(field(m, "phone"))
        self.dob_var.set(field(m, "dob"))
        self.plan_var.set(field(m, "plan", "Monthly"))
        self._update_fee_preview()
        self.name_entry.focus_set()

    def _validate_form(self):
        """Validate every field. Return (name, phone, dob_text, plan) or None if invalid."""
        today = self._today()
        errors = []
        first_bad_widget = None

        def fail(message, widget):
            nonlocal first_bad_widget
            errors.append(message)
            if first_bad_widget is None:
                first_bad_widget = widget

        name, err = validate_name(self.name_var.get())
        if err:
            fail(err, self.name_entry)

        phone, err = validate_phone(self.phone_var.get())
        if not err and self._phone_taken(phone, self.editing_member_id):
            err = f"Phone number {phone} is already registered to another member."
        if err:
            fail(err, self.phone_entry)

        dob, err = validate_dob(self.dob_var.get(), today)
        if err:
            fail(err, self.dob_entry)

        plan = self.plan_var.get()
        old = self._find_member(self.editing_member_id) if self.editing_member_id is not None else None
        plan_changing = old is None or field(old, "plan") != plan
        if plan not in PLANS:
            fail("Please choose a membership plan from the list.", self.plan_box)
        elif dob is not None and plan_changing:
            # Only check age when the member is choosing this plan now. A Youth member
            # who turned 18 can still fix a typo in their name; renewal checks age again.
            err = plan_eligibility_error(plan, calc_age(dob, today))
            if err:
                fail(err, self.plan_box)

        if errors:
            if first_bad_widget is not None:
                first_bad_widget.focus_set()
            self.show_warning("Please fix the following:\n\n" + "\n".join(f"• {e}" for e in errors))
            return None
        return name, phone, str(dob), plan

    def save_member(self):
        result = self._validate_form()
        if result is None:
            return
        name, phone, dob, plan = result
        fee = PLANS[plan][0]

        if self.editing_member_id is not None:
            mid = self.editing_member_id
            m = self._find_member(mid)
            if m is None:
                self.reset_form()
                return self.show_warning("This member no longer exists. The form has been reset.")

            old_plan = field(m, "plan")
            if (field(m, "name"), field(m, "phone"), field(m, "dob"), old_plan) == (name, phone, dob, plan):
                return self.show_warning("No changes were made to this member.")

            if old_plan != plan:
                new_expiry = compute_expiry(plan, self.store.today)
                credit = self._unused_credit(m)
                confirm = messagebox.askyesno(
                    "Confirm Plan Change",
                    f"Change {field(m, 'name')}'s plan from {old_plan} to {plan}?\n\n"
                    f"New plan fee: {money(fee)}\n"
                    f"Refund for unused days of {old_plan}: {money(credit)}\n"
                    f"Net charge: {money(fee - credit)}\n"
                    f"New expiry: {new_expiry}",
                )
                if not confirm:
                    return
                m["plan"] = plan
                m["expires"] = new_expiry
                if credit > 0:
                    self.store.add_payment("Membership", -credit, f"Member #{mid} ({old_plan}) Unused Refund")
                if fee > 0:
                    self.store.add_payment("Membership", fee, f"Member #{mid} ({plan})")

            m["name"] = name
            m["phone"] = phone
            m["dob"] = dob
            self.reset_form()
            self.show_info("Updated", f"Member #{mid} ({name}) updated.")
        else:
            if fee > 0 and not messagebox.askyesno(
                "Confirm Registration",
                f"Register {name} under the {plan} plan?\n\nFee charged: {money(fee)}",
            ):
                return
            mid = self.store.new_id()
            self.store.data["members"].append({
                "id": mid,
                "name": name,
                "phone": phone,
                "dob": dob,
                "plan": plan,
                "expires": compute_expiry(plan, self.store.today),
            })
            if fee > 0:
                self.store.add_payment("Membership", fee, f"Member #{mid} ({plan})")
            self.reset_form()
            self.show_info("Registered", f"Member #{mid} ({name}) registered under {plan}.")

        self.on_refresh()
        self._reselect(mid)

    def renew_selected(self):
        m = self._selected_member("renew")
        if m is None:
            return
        mid = m["id"]
        name = field(m, "name", f"Member #{mid}")
        plan = field(m, "plan")
        if plan not in PLANS:
            return self.show_warning(f"Unknown plan '{plan}'. Please edit the member and choose a valid plan.")

        fee, _, days = PLANS[plan]
        if days == 0:
            return self.show_warning("Pay-As-You-Go members do not require renewal.")

        # Age may have changed since registration (e.g. Youth member turned 18)
        dob = parse_iso(field(m, "dob"))
        if dob is None:
            err = "This member's date of birth is missing or invalid."
        else:
            err = plan_eligibility_error(plan, calc_age(dob, self._today()))
        if err:
            return self.show_warning(f"{err}\n\nPlease edit the member and choose another plan before renewing.")

        exp_day = parse_iso(field(m, "expires"))
        today = self._today()
        if exp_day is not None and exp_day >= today:
            base = exp_day
            days_left = (exp_day - today).days
            # Prevent paying in advance again and again (e.g. clicking Renew repeatedly)
            if days_left > RENEW_WINDOW_DAYS:
                return self.show_warning(
                    f"{name}'s plan is still valid until {exp_day} ({days_left} days left).\n"
                    f"Renewal opens {RENEW_WINDOW_DAYS} days before expiry."
                )
        else:
            base = today  # expired, missing or broken expiry date: restart from today

        new_expiry = compute_expiry(plan, str(base))
        if not messagebox.askyesno(
            "Confirm Renewal",
            f"Renew {name} ({plan})?\n\n"
            f"Fee charged: {money(fee)}\n"
            f"Current expiry: {field(m, 'expires', '-')}\n"
            f"New expiry: {new_expiry}",
        ):
            return

        m["expires"] = new_expiry
        self.store.add_payment("Membership", fee, f"Renewal #{mid} ({plan})")
        self.show_info("Renewed", f"{name} renewed ({plan}) until {new_expiry}.")
        self.on_refresh()
        self._reselect(mid)

    def delete_member(self):
        m = self._selected_member("delete")
        if m is None:
            return
        mid = m["id"]
        name = field(m, "name", f"Member #{mid}")

        upcoming = self._upcoming_bookings(mid)
        if upcoming:
            ids = ", ".join(f"#{b.get('id', '?')}" for b in upcoming)
            return self.show_warning(
                f"{name} still has {len(upcoming)} upcoming court booking(s): {ids}.\n\n"
                "Cancel these bookings in Court Booking before deleting the member."
            )

        matches = self._match_count(mid)
        if matches:
            return self.show_warning(
                f"{name} has {matches} recorded match(es) in Player Rankings.\n\n"
                "Deleting this member would leave those matches without a player."
            )

        message = f"Remove member #{mid} ({name})?"
        if field(m, "expires") != "-" and is_active(m, self.store.today):
            message += f"\n\nTheir {field(m, 'plan')} plan is still active until {field(m, 'expires')}. No refund will be issued."
        if not messagebox.askyesno("Delete Member", message):
            return

        self.store.data["members"].remove(m)
        if self.editing_member_id == mid:
            self.reset_form()
        self.on_refresh()

    def refresh_table(self):
        self.clear_table(self.member_table)
        kw = self.search_var.get().strip().lower()
        kw_digits = digits_only(kw)
        pfilter = self.plan_filter_var.get()
        members = self.store.data["members"]

        # Traverse members with a while loop to apply search and plan filters
        idx = 0
        count = 0
        seen_ids = set()
        while idx < len(members):
            m = members[idx]
            idx += 1
            # A record without an ID, or with an ID already shown, would crash the Treeview
            if "id" not in m or str(m["id"]) in seen_ids:
                continue
            seen_ids.add(str(m["id"]))
            plan = field(m, "plan", "-")
            if pfilter != "All Plans" and plan != pfilter:
                continue
            name = field(m, "name", "(no name)")
            phone = field(m, "phone")
            if kw:
                name_hit = kw in name.lower()
                phone_hit = kw_digits != "" and kw_digits.isdigit() and kw_digits in digits_only(phone)
                if not (name_hit or phone_hit):
                    continue
            status = "Active" if is_active(m, self.store.today) else "Expired"
            disc = f"{percent(PLANS.get(plan, [0, 0, 0])[1])}%"
            tag = "even" if count % 2 == 0 else "odd"
            self.member_table.insert(
                "",
                "end",
                iid=str(m["id"]),
                values=(m["id"], name, phone, field(m, "dob"), plan, disc, field(m, "expires", "-"), status),
                tags=(tag,),
            )
            count += 1
        self.table_title.config(text=f"Registered Members ({count})")

    def refresh(self):
        members = self.store.data["members"]
        active_cnt = sum(1 for m in members if is_active(m, self.store.today))
        vip_cnt = sum(1 for m in members if field(m, "plan") in PREMIUM_PLANS)
        self.kpi_total.config(text=str(len(members)))
        self.kpi_active.config(text=str(active_cnt))
        self.kpi_vip.config(text=str(vip_cnt))
        self._update_fee_preview()
        self.refresh_table()