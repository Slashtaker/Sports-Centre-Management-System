# Membership Registration Module: enables public to register for various
# membership types (e.g., Annual, Monthly, Pay-As-You-Go, VIP, Youth, Senior,
# Family).
# TAN GAO SHEN

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

# import shared settings / helpers from main.py
from main import (
    PLANS, SKY_PRIMARY,
    FONT_BOLD, FONT_TITLE,
    money, warn, parse_id, set_choices, make_table,
)

# preset values
SPORTS = ["Badminton", "Tennis", "Futsal", "Swimming", "Table Tennis"]
START_RATING = 1000          # every new player starts with this rating
YOUTH_MAX_AGE = 17           # Youth plan: 17 and below
SENIOR_MIN_AGE = 60          # Senior plan: 60 and above


def get_age(dob):
    born = date.fromisoformat(dob)
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def valid_phone(phone):
    digits = phone.replace("-", "")
    return digits.isdigit() and digits.startswith("01") and 10 <= len(digits) <= 11


# MembershipTab ui
class MembershipTab:
    def __init__(self, notebook, store, on_refresh):
        self.store = store
        self.on_refresh = on_refresh

        # older json files have no "players" list yet, so create an empty one
        self.store.data.setdefault("players", [])

        self.frame = ttk.Frame(notebook, padding=18)
        notebook.add(self.frame, text="  Membership")
        self.build_ui()

    def build_ui(self):
        ttk.Label(self.frame, text="Membership & Players", font=FONT_TITLE).pack(anchor="w", pady=(0, 10))

        # ---------------- register new member form
        form = ttk.LabelFrame(self.frame, text="Register New Member", padding=12)
        form.pack(fill="x", pady=4)

        self.name_entry = self.add_entry(form, "Full Name", 0, 24)
        self.phone_entry = self.add_entry(form, "Phone (e.g. 012-3456789)", 1, 18)
        self.dob_entry = self.add_entry(form, "Date of Birth (YYYY-MM-DD)", 2, 18)

        ttk.Label(form, text="Plan", style="Card.TLabel").grid(row=0, column=3, sticky="w", padx=6)
        self.plan_box = ttk.Combobox(form, values=list(PLANS), state="readonly", width=15)
        self.plan_box.grid(row=1, column=3, padx=6, pady=(2, 0))
        self.plan_box.current(1)
        self.plan_box.bind("<<ComboboxSelected>>", self.update_plan_info)

        ttk.Button(form, text="Register", style="Primary.TButton", command=self.register).grid(row=1, column=4, padx=10)

        self.plan_label = ttk.Label(form, text="", style="Card.TLabel", font=FONT_BOLD, foreground=SKY_PRIMARY)
        self.plan_label.grid(row=2, column=0, columnspan=5, sticky="w", padx=6, pady=(8, 0))

        # ---------------- member list + renew / delete
        member_header = ttk.Frame(self.frame)
        member_header.pack(fill="x", pady=(12, 4))
        ttk.Label(member_header, text="Members", font=FONT_BOLD).pack(side="left")
        ttk.Button(member_header, text="Delete Selected", style="Danger.TButton", command=self.delete_member).pack(side="right")
        ttk.Button(member_header, text="Renew Selected", style="Primary.TButton", command=self.renew_member).pack(side="right", padx=6)
        self.member_table = make_table(
            self.frame, ("ID", "Name", "Phone", "Age", "Plan", "Expires", "Status"), 6,
            [60, 210, 130, 60, 130, 120, 100],
        )

        # ---------------- add player form (players are used by the Ranking module)
        pform = ttk.LabelFrame(self.frame, text="Add Player (shown in Ranking)", padding=12)
        pform.pack(fill="x", pady=(14, 4))

        ttk.Label(pform, text="Linked Member", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        self.link_box = ttk.Combobox(pform, values=[], state="readonly", width=24)
        self.link_box.grid(row=1, column=0, padx=6, pady=(2, 0))
        self.link_box.bind("<<ComboboxSelected>>", self.member_chosen)

        self.player_entry = self.add_entry(pform, "Player Name", 1, 24)

        ttk.Label(pform, text="Sport", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        self.sport_box = ttk.Combobox(pform, values=SPORTS, state="readonly", width=15)
        self.sport_box.grid(row=1, column=2, padx=6, pady=(2, 0))
        self.sport_box.current(0)

        ttk.Button(pform, text="Add Player", style="Primary.TButton", command=self.add_player).grid(row=1, column=3, padx=10)

        # ---------------- player list
        player_header = ttk.Frame(self.frame)
        player_header.pack(fill="x", pady=(12, 4))
        ttk.Label(player_header, text="Players", font=FONT_BOLD).pack(side="left")
        ttk.Button(player_header, text="Remove Selected Player", style="Danger.TButton", command=self.delete_player).pack(side="right")
        self.player_table = make_table(
            self.frame, ("ID", "Name", "Sport", "Member", "Rating", "Wins", "Losses"), 4,
            [60, 210, 130, 210, 80, 70, 70],
        )

    def add_entry(self, parent, label, col, width):
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=0, column=col, sticky="w", padx=6)
        entry = ttk.Entry(parent, width=width)
        entry.grid(row=1, column=col, padx=6, pady=(2, 0))
        return entry

    def update_plan_info(self, event=None):
        plan = self.plan_box.get()
        fee, discount, days = PLANS[plan]
        length = "No expiry" if days == 0 else f"{days} days"
        text = f"{plan}:  Fee {money(fee)}   |   Court discount {discount * 100:.0f}%   |   {length}"
        if plan == "Youth":
            text += f"   |   Age {YOUTH_MAX_AGE} and below"
        elif plan == "Senior":
            text += f"   |   Age {SENIOR_MIN_AGE} and above"
        self.plan_label.config(text=text)

    # ================================================================ members

    def register(self):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        dob = self.dob_entry.get().strip()
        plan = self.plan_box.get()

        if not name:
            return warn("Please enter the member's name.")
        if not valid_phone(phone):
            return warn("Phone number must look like 012-3456789.")
        try:
            age = get_age(dob)
        except ValueError:
            return warn("Date of birth must be in YYYY-MM-DD format, e.g. 2001-03-12.")
        if age < 0 or age > 120:
            return warn("Please enter a real date of birth.")
        if plan == "Youth" and age > YOUTH_MAX_AGE:
            return warn(f"The Youth plan is only for members aged {YOUTH_MAX_AGE} and below.")
        if plan == "Senior" and age < SENIOR_MIN_AGE:
            return warn(f"The Senior plan is only for members aged {SENIOR_MIN_AGE} and above.")
        for m in self.store.data["members"]:
            if m["phone"] == phone:
                return warn(f"This phone number is already registered to {m['name']}.")

        fee, discount, days = PLANS[plan]
        if not messagebox.askyesno("Confirm registration", f"Register {name} on the {plan} plan?\nFee: {money(fee)}"):
            return

        member_id = self.store.new_id()
        expires = "-" if days == 0 else str(date.today() + timedelta(days=days))
        self.store.data["members"].append({
            "id": member_id, "name": name, "phone": phone,
            "dob": dob, "plan": plan, "expires": expires,
        })
        if fee > 0:
            self.store.add_payment("Membership Fee", fee, f"Member #{member_id} ({plan})")

        for entry in (self.name_entry, self.phone_entry, self.dob_entry):
            entry.delete(0, "end")

        messagebox.showinfo("Registered", f"{name} is now member #{member_id}.\nPaid: {money(fee)}")
        self.on_refresh()

    def selected_member(self):
        selected = self.member_table.selection()
        if not selected:
            warn("Select a member in the table first.")
            return None
        member_id = int(selected[0])
        for m in self.store.data["members"]:
            if m["id"] == member_id:
                return m
        return None

    def renew_member(self):
        m = self.selected_member()
        if m is None:
            return

        fee, discount, days = PLANS[m["plan"]]
        if days == 0:
            return warn("Pay-As-You-Go members do not need to renew.")

        # still active -> add on top of the old expiry; expired -> start from today
        if m["expires"] >= self.store.today:
            start = date.fromisoformat(m["expires"])
        else:
            start = date.today()
        new_expiry = str(start + timedelta(days=days))

        if not messagebox.askyesno("Renew membership", f"Renew {m['name']} ({m['plan']}) until {new_expiry}?\nFee: {money(fee)}"):
            return

        m["expires"] = new_expiry
        self.store.add_payment("Membership Fee", fee, f"Renew #{m['id']} ({m['plan']})")
        self.on_refresh()

    def delete_member(self):
        m = self.selected_member()
        if m is None:
            return

        for b in self.store.data["bookings"]:
            if b["member"] == m["id"] and b["date"] >= self.store.today:
                return warn("This member still has upcoming court bookings. Cancel them first.")

        if not messagebox.askyesno("Delete member", f"Delete member #{m['id']} {m['name']}?\nMembership fees are not refunded."):
            return

        self.store.data["members"].remove(m)
        # keep the player's ranking record, just unlink it from the deleted member
        for p in self.store.data["players"]:
            if p["member"] == m["id"]:
                p["member"] = 0
        self.on_refresh()

    # ================================================================ players

    def member_chosen(self, event=None):
        member_id = parse_id(self.link_box.get())
        if member_id != 0:
            self.player_entry.delete(0, "end")
            self.player_entry.insert(0, self.store.member_name(member_id))

    def add_player(self):
        name = self.player_entry.get().strip()
        sport = self.sport_box.get()
        member_id = parse_id(self.link_box.get())

        if not name:
            return warn("Please enter the player's name.")
        for p in self.store.data["players"]:
            if p["name"].lower() == name.lower() and p["sport"] == sport:
                return warn(f"{name} is already a {sport} player.")

        player_id = self.store.new_id()
        self.store.data["players"].append({
            "id": player_id, "name": name, "sport": sport, "member": member_id,
            "rating": START_RATING, "wins": 0, "losses": 0, "joined": self.store.today,
        })
        self.player_entry.delete(0, "end")
        messagebox.showinfo("Player added", f"{name} added to {sport} rankings (rating {START_RATING}).")
        self.on_refresh()

    def delete_player(self):
        selected = self.player_table.selection()
        if not selected:
            return warn("Select a player in the table first.")

        player_id = int(selected[0])
        for p in self.store.data["players"]:
            if p["id"] == player_id:
                if messagebox.askyesno("Remove player", f"Remove {p['name']} ({p['sport']}) from the rankings?"):
                    self.store.data["players"].remove(p)
                    self.on_refresh()
                return

    # refresh both tables when anything changes
    def refresh(self):
        self.update_plan_info()

        for row in self.member_table.get_children():
            self.member_table.delete(row)
        for idx, m in enumerate(self.store.data["members"]):
            if m["expires"] == "-":
                status = "No expiry"
            elif m["expires"] >= self.store.today:
                status = "Active"
            else:
                status = "Expired"
            try:
                age = get_age(m["dob"])
            except (KeyError, ValueError):
                age = "-"
            tag = "even" if idx % 2 == 0 else "odd"
            values = (m["id"], m["name"], m["phone"], age, m["plan"], m["expires"], status)
            self.member_table.insert("", "end", iid=str(m["id"]), values=values, tags=(tag,))

        # linked-member dropdown for players (0 = not a member)
        set_choices(self.link_box, ["0 - Not a member"] + self.store.member_choices()[1:])

        for row in self.player_table.get_children():
            self.player_table.delete(row)
        for idx, p in enumerate(self.store.data["players"]):
            member = self.store.member_name(p["member"]) if p["member"] != 0 else "-"
            tag = "even" if idx % 2 == 0 else "odd"
            values = (p["id"], p["name"], p["sport"], member, p["rating"], p["wins"], p["losses"])
            self.player_table.insert("", "end", iid=str(p["id"]), values=values, tags=(tag,))