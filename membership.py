"""
Module 2: Membership Registration Module
Description:
    Manages public member registration across Annual, Monthly, Pay-As-You-Go,
    VIP, Youth, Senior, and Family plans with full CRUD lifecycle (Register,
    Search/View, Renew/Update, Remove), KPI tracking, and CSV roster export.
"""
import csv
import tkinter as tk
from datetime import date, timedelta
from tkinter import filedialog, messagebox, ttk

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


def compute_expiry(plan_name, start_day_iso):
    """Calculate membership expiry ISO date based on selected plan duration."""
    days = PLANS.get(plan_name, [0, 0, 0])[2]
    match days:
        case 0:
            return "-"
        case _:
            base = date.fromisoformat(start_day_iso)
            return str(base + timedelta(days=days))


class MembershipTab(Tab):
    """Membership Registration & Plan Lifecycle Management tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__editing_member_id = None
        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.dob_var = tk.StringVar(value="2000-01-01")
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

        ttk.Label(form, text="Full Name", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.name_var, width=22).grid(row=1, column=0, padx=6, pady=(3, 0))

        ttk.Label(form, text="Phone Number", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.phone_var, width=16).grid(row=1, column=1, padx=6, pady=(3, 0))

        ttk.Label(form, text="DOB (YYYY-MM-DD)", style="CardBold.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.dob_var, width=14).grid(row=1, column=2, padx=6, pady=(3, 0))

        ttk.Label(form, text="Membership Plan", style="CardBold.TLabel").grid(row=0, column=3, sticky="w", padx=6)
        plan_box = ttk.Combobox(form, textvariable=self.plan_var, values=list(PLANS.keys()), state="readonly", width=16)
        plan_box.grid(row=1, column=3, padx=6, pady=(3, 0))
        plan_box.bind("<<ComboboxSelected>>", lambda _e: self._update_fee_preview())

        self.fee_lbl = ttk.Label(form, text="Fee: RM 60.00", style="Card.TLabel", font=("Segoe UI", 11, "bold"), foreground=SKY_PRIMARY)
        self.fee_lbl.grid(row=1, column=4, padx=14)

        self.save_btn = ttk.Button(form, text="Register Member", style="Primary.TButton", command=self.save_member)
        self.save_btn.grid(row=1, column=5, padx=4)

        self.reset_btn = ttk.Button(form, text="Reset", style="Ghost.TButton", command=self.reset_form)
        self.reset_btn.grid(row=1, column=6, padx=4)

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
        ttk.Button(bar, text="Export CSV", style="Ghost.TButton", command=self.export_members_csv).pack(side="right", padx=(0, 6))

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
        self.fee_lbl.config(text=f"Fee: {money(fee)} ({int(disc * 100)}% off)")

    def reset_form(self):
        self.editing_member_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.dob_var.set("2000-01-01")
        self.plan_var.set("Monthly")
        self._update_fee_preview()

    def load_selected(self):
        sel = self.member_table.selection()
        if not sel:
            return self.show_warning("Select a member row first.")
        mid = int(sel[0])
        for m in self.store.data["members"]:
            if m["id"] == mid:
                self.editing_member_id = mid
                self.name_var.set(m["name"])
                self.phone_var.set(m["phone"])
                self.dob_var.set(m["dob"])
                self.plan_var.set(m["plan"])
                self._update_fee_preview()
                return

    def save_member(self):
        name = self.name_var.get().strip()
        phone = self.phone_var.get().strip()
        dob = self.dob_var.get().strip()
        plan = self.plan_var.get()

        if len(name) < 2:
            return self.show_warning("Please enter a valid member full name.")
        if len(phone) < 7:
            return self.show_warning("Please enter a valid contact phone number.")
        try:
            date.fromisoformat(dob)
        except ValueError:
            return self.show_warning("DOB must follow YYYY-MM-DD format (e.g., 2002-05-18).")

        fee = PLANS[plan][0]
        if self.editing_member_id is not None:
            mid = self.editing_member_id
            for m in self.store.data["members"]:
                if m["id"] == mid:
                    old_plan = m["plan"]
                    m["name"] = name
                    m["phone"] = phone
                    m["dob"] = dob
                    if old_plan != plan:
                        m["plan"] = plan
                        m["expires"] = compute_expiry(plan, self.store.today)
                        if fee > 0:
                            self.store.add_payment("Membership", fee, f"Member #{mid} ({plan})")
                    break
            self.reset_form()
            self.show_info("Updated", f"Member #{mid} ({name}) updated.")
        else:
            mid = self.store.new_id()
            expires = compute_expiry(plan, self.store.today)
            self.store.data["members"].append({
                "id": mid,
                "name": name,
                "phone": phone,
                "dob": dob,
                "plan": plan,
                "expires": expires,
            })
            if fee > 0:
                self.store.add_payment("Membership", fee, f"Member #{mid} ({plan})")
            self.reset_form()
            self.show_info("Registered", f"Member #{mid} ({name}) registered under {plan}.")

        self.on_refresh()

    def renew_selected(self):
        sel = self.member_table.selection()
        if not sel:
            return self.show_warning("Select a member to renew.")
        mid = int(sel[0])
        for m in self.store.data["members"]:
            if m["id"] == mid:
                plan = m["plan"]
                fee, _, days = PLANS.get(plan, [0, 0, 0])
                if days == 0:
                    return self.show_warning("Pay-As-You-Go members do not require renewal.")
                base = m["expires"] if (m["expires"] != "-" and m["expires"] >= self.store.today) else self.store.today
                m["expires"] = compute_expiry(plan, base)
                self.store.add_payment("Membership", fee, f"Renewal #{mid} ({plan})")
                self.show_info("Renewed", f"{m['name']} renewed ({plan}) until {m['expires']}.")
                self.on_refresh()
                return

    def delete_member(self):
        sel = self.member_table.selection()
        if not sel:
            return self.show_warning("Select a member to delete.")
        mid = int(sel[0])
        for m in self.store.data["members"]:
            if m["id"] == mid:
                if messagebox.askyesno("Delete Member", f"Remove member #{mid} ({m['name']})?"):
                    self.store.data["members"].remove(m)
                    if self.editing_member_id == mid:
                        self.reset_form()
                    self.on_refresh()
                return

    def export_members_csv(self):
        """Export the registered member roster to a CSV file."""
        members = self.store.data["members"]
        if not members:
            return self.show_warning("No members available to export.")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"members_{self.store.today}.csv",
            title="Export Member Roster",
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Member ID", "Name", "Phone", "DOB", "Plan", "Expires", "Status"])
                for m in members:
                    status = "Active" if (m["expires"] == "-" or m["expires"] >= self.store.today) else "Expired"
                    writer.writerow([m["id"], m["name"], m["phone"], m["dob"], m["plan"], m["expires"], status])
            self.show_info("Exported", f"Saved {len(members)} member(s) to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Unable to export CSV file:\n{exc}")

    def refresh_table(self):
        self.clear_table(self.member_table)
        kw = self.search_var.get().strip().lower()
        pfilter = self.plan_filter_var.get()
        members = self.store.data["members"]

        # Traverse members with a while loop to apply search and plan filters
        idx = 0
        count = 0
        while idx < len(members):
            m = members[idx]
            idx += 1
            if pfilter != "All Plans" and m["plan"] != pfilter:
                continue
            if kw and kw not in m["name"].lower() and kw not in m["phone"].lower():
                continue
            active = m["expires"] == "-" or m["expires"] >= self.store.today
            status = "Active" if active else "Expired"
            disc = f"{int(PLANS.get(m['plan'], [0, 0, 0])[1] * 100)}%"
            tag = "even" if count % 2 == 0 else "odd"
            self.member_table.insert(
                "",
                "end",
                iid=str(m["id"]),
                values=(m["id"], m["name"], m["phone"], m["dob"], m["plan"], disc, m["expires"], status),
                tags=(tag,),
            )
            count += 1
        self.table_title.config(text=f"Registered Members ({count})")

    def refresh(self):
        members = self.store.data["members"]
        active_cnt = sum(1 for m in members if m["expires"] == "-" or m["expires"] >= self.store.today)
        vip_cnt = sum(1 for m in members if m["plan"] in PREMIUM_PLANS)
        self.kpi_total.config(text=str(len(members)))
        self.kpi_active.config(text=str(active_cnt))
        self.kpi_vip.config(text=str(vip_cnt))
        self._update_fee_preview()
        self.refresh_table()