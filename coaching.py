# Jonathan
# AMCS1034 Software Development Fundamentals Practical Assignment
# Application (E) : Sports Centre Management System
# Module          : Coaching & Class Management Module (one tab of main.py)

import math
import os
import tkinter as tk
from copy import deepcopy
from datetime import datetime
from tkinter import messagebox, ttk

# Shared colours, fonts, and UI helpers
from Utils import (
    BG_MAIN,
    CARD_WHITE,
    COACHING_FILE,
    TEXT_MUTED,
    FONT_BODY,
    FONT_BOLD,
    FONT_TITLE,
    Tab,
    money,
    make_table,
)

# ============================================================
#  Section 1 : Constants ( values used by the whole module )
# ============================================================

file_name = str(COACHING_FILE)          # Store coaching records beside the application
max_daily_hours = 8                     # Coach working hours per day
date_format = "%d-%b-%Y"                # Date format : 22-NOV-2026

# Dictionary : Sports available with respective price per hour (RM)
sport_rates = {"Swimming": 50.00, "Badminton": 40.00,
               "Yoga": 30.00, "Pickleball": 45.00}

# Tuple : Tuple is suitable for unchanged session types
session_types = ("Private", "Group")

# Table columns : Heading and width in pixels
column_names = ("ID", "Type", "Coach", "Sport", "Date", "Hours", "Pax", "Fee (RM)", "Commission (RM)")
column_widths = (60, 80, 160, 110, 110, 70, 60, 100, 130)

# =====================================================
#  Section 2 : Classes ( encapsulation + inheritance )
# =====================================================

class Session:
    """Base class : Stores one coaching session details."""
    def __init__(self, session_id, coach, sport, date, hours, participants):
        # Encapsulation : Two "__" make these attributes private
        self.__session_id = session_id
        self.__coach = coach
        self.__sport = sport
        self.__date = date
        self.set_hours(hours)
        self.set_participants(participants)

    # Getters : Other code reads private data through these
    def get_session_id(self):
        return self.__session_id

    def get_coach(self):
        return self.__coach

    def get_sport(self):
        return self.__sport

    def get_date(self):
        return self.__date

    def get_hours(self):
        return self.__hours

    def get_participants(self):
        return self.__participants

    # Setters : Data checked before saving
    def set_hours(self, hours):
        if not math.isfinite(hours) or hours < 0.5 or hours > max_daily_hours:
            raise ValueError("Hours must be in between 0.5 and 8.")
        self.__hours = hours

    def set_participants(self, participants):
        if participants < 1 or participants > 20:
            raise ValueError("Participants must be in between 1 and 20.")
        self.__participants = participants

    # Calculation
    def get_type(self) -> str:
        return "Session"

    def get_total_fee(self):
        # .get() returns 0 if the sport is not in the dictionary
        return self.__hours * sport_rates.get(self.__sport, 0)

    def get_commission_rate(self):
        return 0.30

    def get_commission(self):
        return self.get_total_fee() * self.get_commission_rate()

    def to_line(self):
        """Convert the record into one line of text for the file."""
        return (f"{self.get_type()}|{self.__session_id}|{self.__coach}|"
                f"{self.__sport}|{self.__date}|{self.__hours}|{self.__participants}")

class PrivateSession(Session):
    """Child class : One coach teaches one student."""
    def __init__(self, session_id, coach, sport, date, hours, participants = 1):
        super().__init__(session_id, coach, sport, date, hours, 1)   # super() calls the parent class

    # Override : Replace the parent's version of the method
    def get_type(self) -> str:
        return "Private"

    def get_commission_rate(self):
        return 0.40

class GroupClass(Session):
    """Child class : One coach teaches many students."""
    def get_type(self) -> str:
        return "Group"

    # Override : Every student pays the hourly fee
    def get_total_fee(self):
        return super().get_total_fee() * self.get_participants()

    def get_commission_rate(self):
        return 0.15

# ==========================================================
#  Section 3 : User-Defined Functions ( logic without GUI )
# ==========================================================

def make_session(session_type, session_id, coach, sport, date, hours, participants):
    """Create the correct object depending on the session type."""
    match session_type:
        case "Private":
            return PrivateSession(session_id, coach, sport, date, hours)
        case "Group":
            return GroupClass(session_id, coach, sport, date, hours, participants)
        case _:
            raise ValueError("Session type must be Private or Group.")

def is_valid_date(text):
    """Return True if the text is a real date in DD-MMM-YYYY format."""
    try:
        datetime.strptime(text, date_format)
        return True
    except ValueError:
        return False

def load_sessions():
    """Read every line from the file and return a list of session objects."""
    sessions = []
    if not os.path.exists(file_name):
        return sessions                             # First running : NO file yet
    try:
        with open(file_name, "r", encoding="utf-8") as file:
            for line in file:
                parts = line.strip().split("|")
                try:
                    sessions.append(make_session(parts[0], parts[1], parts[2], parts[3],
                                                 parts[4], float(parts[5]), int(parts[6])))
                except (ValueError, IndexError):
                    continue                        # Skip an empty or damaged line
    except (OSError, UnicodeError):
        messagebox.showwarning("File Error!", "Could not read " + file_name)
    return sessions

def save_sessions(sessions):
    """Write all session records back into the file."""
    try:
        with open(file_name, "w", encoding="utf-8") as file:
            file.writelines(session.to_line() + "\n" for session in sessions)
        return True
    except OSError:
        messagebox.showerror("File Error!", "Could not save " + file_name)
        return False

def generate_id(sessions):
    """Create a new ID such as S001, S002 that is not used yet."""
    used_ids = []
    for session in sessions:
        used_ids.append(session.get_session_id())
    number = 1
    while "S" + str(number).zfill(3) in used_ids:   # Keep counting up until the ID is free
        number += 1
    return "S" + str(number).zfill(3)

def find_session(sessions, session_id):
    """Return the session with the given ID, or None if not found."""
    for session in sessions:
        if session.get_session_id() == session_id:
            return session
    return None

def get_coach_hours_on_date(sessions, coach, date, ignore_id = ""):
    """Add up the hours a coach already works on one date."""
    total = 0
    for session in sessions:
        if session.get_coach() == coach and session.get_date() == date and session.get_session_id() != ignore_id:
            total += session.get_hours()
    return total

def search_sessions(sessions, field, keyword):
    """Return the sessions that contain the keyword in the chosen field."""
    keyword = keyword.strip().lower()
    results = []
    for session in sessions:
        match field:
            case "Session ID":
                text = session.get_session_id()
            case "Coach":
                text = session.get_coach()
            case "Sport":
                text = session.get_sport()
            case _:
                text = session.get_session_id() + " " + session.get_coach() + " " + session.get_sport()
        if keyword in text.lower():
            results.append(session)
    return results

def build_coach_summary(sessions):
    """Return a dictionary : Coach name --> [total hours, total commission]."""
    coach_set = set()                               # A set keeps only unique names
    for session in sessions:
        coach_set.add(session.get_coach())

    summary = {}
    for coach in sorted(coach_set):
        summary[coach] = [0, 0]
    for session in sessions:
        summary[session.get_coach()][0] += session.get_hours()
        summary[session.get_coach()][1] += session.get_commission()
    return summary

# =======================
#  Section 4 : GUI Class
# =======================

class CoachingTab(Tab):
    """One tab of the main program : Coaching & Class Management.

    Inherits the shared tab frame and helpers from Tab; overrides refresh().
    """
    def __init__(self, notebook, store, refresh_all):
        super().__init__(notebook, store, refresh_all, title="  Coaching & Classes")
        self.__sessions = load_sessions()   # Private list of Session objects
        self.__selected_id = ""              # ID of the row that the user clicked

        # StringVar holds the value chosen by a group of radio buttons
        self.type_var = tk.StringVar(value = "Private")
        self.sport_var = tk.StringVar(value = "Swimming")
        self.search_var = tk.StringVar(value = "Coach")

        # Two extra styles with the same colours as main.py
        style = ttk.Style()
        style.configure("Card.TFrame", background = CARD_WHITE)
        style.configure("Card.TRadiobutton", background = CARD_WHITE, font = FONT_BODY)

        self.create_widgets()
        self.refresh()

    def add_field(self, parent, text, row, column):
        """A label with an input box next to it. Returns the input box."""
        ttk.Label(parent, text = text, style = "Card.TLabel").grid(row = row, column = column, sticky = "w", pady = 6)
        entry = ttk.Entry(parent, width = 22, font = FONT_BODY)
        entry.grid(row = row, column = column + 1, sticky = "w", padx = (8, 24))
        return entry

    def add_radios(self, parent, choices, variable, command = None):
        """One radio button for every choice."""
        for choice in choices:
            ttk.Radiobutton(parent, text = choice, variable = variable, value = choice,
                            style = "Card.TRadiobutton", command = command or (lambda: None)).pack(side = "left", padx = (0, 12))

    # ---------- Building the screen ----------
    def create_widgets(self):
        ttk.Label(self.frame, text = "Coaching & Class Management", font = FONT_TITLE).grid(row = 0, column = 0, sticky = "w", pady = (0, 10))

        # Box 1 : Session details form
        form = ttk.LabelFrame(self.frame, text = " Session Details ", padding = 12)
        form.grid(row = 1, column = 0, sticky = "ew")

        self.coach_entry = self.add_field(form, "Coach Name", 0, 0)
        self.date_entry = self.add_field(form, "Date (DD-MMM-YYYY)", 0, 2)
        self.hours_entry = self.add_field(form, "Hours (0.5 - 8)", 1, 2)
        self.people_entry = self.add_field(form, "Participants", 3, 0)

        ttk.Label(form, text = "Session Type", style = "Card.TLabel").grid(row = 1, column = 0, sticky = "w", pady = 6)
        type_box = ttk.Frame(form, style = "Card.TFrame")
        type_box.grid(row = 1, column = 1, sticky = "w", padx = (8, 24))
        self.add_radios(type_box, session_types, self.type_var, self.toggle_participants)

        ttk.Label(form, text = "Sport", style = "Card.TLabel").grid(row = 2, column = 0, sticky = "w", pady = 6)
        sport_box = ttk.Frame(form, style = "Card.TFrame")
        sport_box.grid(row = 2, column = 1, columnspan = 3, sticky = "w", padx = (8, 0))
        self.add_radios(sport_box, sport_rates, self.sport_var)

        ttk.Label(form, text = "Group only, 2 - 20      Example date : 01-JAN-2027",
                  style = "Card.TLabel", foreground = TEXT_MUTED).grid(row = 3, column = 2, columnspan = 2, sticky = "w")
        self.selected_label = ttk.Label(form, text = "Click a row in the table to edit or delete it.",
                                        style = "Card.TLabel", foreground = TEXT_MUTED)
        self.selected_label.grid(row = 4, column = 0, columnspan = 4, sticky = "w", pady = (8, 0))

        # Action buttons : Created with a loop
        button_row = ttk.Frame(self.frame)
        button_row.grid(row = 2, column = 0, sticky = "w", pady = 10)
        buttons = (("Add Session", "Primary.TButton", self.add_session),
                   ("Update", "Primary.TButton", self.update_session),
                   ("Delete", "Danger.TButton", self.delete_session),
                   ("Clear", "Primary.TButton", self.clear_form),
                   ("Coach Report", "Primary.TButton", self.show_report))
        for text, style, command in buttons:
            ttk.Button(button_row, text = text, style = style, command = command).pack(side = "left", padx = (0, 8))

        # Box 2 : Search
        search_box = ttk.LabelFrame(self.frame, text = " Search ", padding = 10)
        search_box.grid(row = 3, column = 0, sticky = "ew")
        ttk.Label(search_box, text = "Search by", style = "Card.TLabel").pack(side = "left", padx = (0, 8))
        self.add_radios(search_box, ("Coach", "Sport", "Session ID", "All"), self.search_var)
        self.search_entry = ttk.Entry(search_box, width = 20, font = FONT_BODY)
        self.search_entry.pack(side = "left", padx = 8)
        ttk.Button(search_box, text = "Search", style = "Primary.TButton", command = self.search_session).pack(side = "left", padx = (0, 8))
        ttk.Button(search_box, text = "Show All", style = "Primary.TButton", command = self.show_all).pack(side = "left")

        # Summary line + records table (make_table comes from main.py)
        self.summary_label = ttk.Label(self.frame, text = "", font = FONT_BOLD)
        self.summary_label.grid(row = 4, column = 0, sticky = "w", pady = (10, 4))
        table_holder = ttk.Frame(self.frame)
        table_holder.grid(row = 5, column = 0, sticky = "ew")
        self.table = make_table(table_holder, column_names, 8, column_widths)
        self.table.bind("<<TreeviewSelect>>", self.select_row)

        self.status_label = ttk.Label(self.frame, text = "Ready.", style = "Muted.TLabel")
        self.status_label.grid(row = 6, column = 0, sticky = "w", pady = (8, 0))

        self.toggle_participants()          # Starts locked because Private is chosen first

    @property
    def sessions(self):
        """Return a read-only view of the session list."""
        return tuple(deepcopy(self.__sessions))

    @property
    def selected_id(self):
        """Return the selected session id without exposing it for assignment."""
        return self.__selected_id

    # ---------- Override Tab.refresh(): called by main.py after any tab saves ----------
    def refresh(self):
        self.show_records(self.sessions)
        self.update_summary()

    def toggle_participants(self):
        """Private = always 1 student, so the box is locked. Group = user types."""
        self.people_entry.config(state = "normal")
        self.people_entry.delete(0, tk.END)
        if self.type_var.get() == "Private":
            self.people_entry.insert(0, "1")
            self.people_entry.config(state = "disabled")

    # ---------- Showing data ----------
    def show_records(self, session_list):
        """Clear the table, then add one row for every session in the list."""
        self.clear_table(self.table)

        for row_number, session in enumerate(session_list):
            if row_number % 2 == 0:
                tag = "even"
            else:
                tag = "odd"
            self.table.insert("", "end", tags = (tag,), values = (
                session.get_session_id(), session.get_type(), session.get_coach(),
                session.get_sport(), session.get_date(), session.get_hours(),
                session.get_participants(), f"{session.get_total_fee():.2f}",
                f"{session.get_commission():.2f}"))

    def update_summary(self):
        """Add up all sessions and show one summary line."""
        total_hours = 0
        total_commission = 0
        for session in self.sessions:
            total_hours += session.get_hours()
            total_commission += session.get_commission()
        self.summary_label.config(text = f"Total sessions : {len(self.sessions)}"
                                         f"Total hours : {total_hours}"
                                         f"Total commission : {money(total_commission)}")

    def show_all(self):
        self.search_entry.delete(0, tk.END)
        self.refresh()
        self.status_label.config(text = "Showing all records.")

    def clear_form(self):
        """Empty every input box."""
        self.__selected_id = ""
        self.selected_label.config(text = "Click a row in the table to edit or delete it.")
        for box in (self.coach_entry, self.date_entry, self.hours_entry):
            box.delete(0, tk.END)
        self.type_var.set("Private")
        self.sport_var.set("Swimming")
        self.toggle_participants()

    def select_row(self, event):
        """When the user clicks a row, copy that record into the form."""
        chosen = self.table.selection()
        if len(chosen) == 0:
            return
        session = find_session(self.sessions, str(self.table.item(chosen[0])["values"][0]))
        if session is None:
            return

        self.__selected_id = session.get_session_id()
        self.selected_label.config(text = "Editing session " + self.selected_id + " : change the details, then click Update.")
        self.type_var.set(session.get_type())
        self.toggle_participants()
        self.sport_var.set(session.get_sport())
        for box, value in ((self.coach_entry, session.get_coach()), (self.date_entry, session.get_date()),
                           (self.hours_entry, str(session.get_hours()))):
            box.delete(0, tk.END)
            box.insert(0, value)
        if session.get_type() == "Group":
            self.people_entry.insert(0, str(session.get_participants()))

    # ---------- Reading and checking the form ----------
    def get_form_data(self):
        """Read the form, check every value and return them as a tuple."""
        session_type = self.type_var.get()
        sport = self.sport_var.get()
        coach = self.coach_entry.get().strip().title()    # strip() removes spaces, title() capitalises
        date = self.date_entry.get().strip()

        if coach == "":
            raise ValueError("Coach name cannot be empty.")
        if not coach.replace(" ", "").isalpha():
            raise ValueError("Coach name must contain letters only.")
        if not is_valid_date(date):
            raise ValueError("Date must be a real date like 01-JAN-2027.")
        date = datetime.strptime(date, date_format).strftime(date_format).upper()   # 1-jan-2027 becomes 01-JAN-2027

        try:
            hours = float(self.hours_entry.get())
        except ValueError:
            raise ValueError("Hours must be a number.")
        if not math.isfinite(hours) or hours < 0.5 or hours > max_daily_hours:
            raise ValueError("Hours must be in between 0.5 and 8.")

        participants = 1                                  # Private always has 1 student
        if session_type == "Group":
            try:
                participants = int(self.people_entry.get())
            except ValueError:
                raise ValueError("Participants must be a whole number.")
            if participants < 2:
                raise ValueError("A group class needs at least 2 participants.")

        return session_type, coach, sport, date, hours, participants

    def check_daily_limit(self, coach, date, hours, ignore_id = ""):
        """Stop the coach from working more than 8 hours in one day."""
        already = get_coach_hours_on_date(self.sessions, coach, date, ignore_id)
        if already + hours > max_daily_hours:
            raise ValueError(f"{coach} already has {already} hour(s) on {date}.\nMaximum is {max_daily_hours} hours per day.")

    # ---------- Create ----------
    def add_session(self):
        try:
            session_type, coach, sport, date, hours, participants = self.get_form_data()
            self.check_daily_limit(coach, date, hours)
            new_id = generate_id(self.sessions)
            session = make_session(session_type, new_id, coach, sport, date, hours, participants)
            updated_sessions = self.__sessions + [session]

            if save_sessions(updated_sessions):
                self.__sessions = updated_sessions
                # The fee goes to the shared payments list, so the finance tab can see it
                self.store.add_payment("Coaching", session.get_total_fee(), "Session " + new_id)
                self.request_refresh()
                self.clear_form()
                self.status_label.config(text = f"Session {new_id} added. Fee : {money(session.get_total_fee())}")
        except ValueError as error:
            self.show_warning(str(error))

    # ---------- Update ----------
    def update_session(self):
        if self.selected_id == "":
            self.show_warning("Click a row in the table first.")
            return
        try:
            session_type, coach, sport, date, hours, participants = self.get_form_data()
            self.check_daily_limit(coach, date, hours, self.selected_id)
            old_session = find_session(self.sessions, self.selected_id)
            if old_session is None:
                return self.show_warning("That session no longer exists.")
            old_fee = old_session.get_total_fee()
            new_session = make_session(session_type, self.selected_id, coach, sport, date, hours, participants)
            updated_sessions = list(self.sessions)
            for index, session in enumerate(updated_sessions):
                if session.get_session_id() == self.selected_id:
                    updated_sessions[index] = new_session
                    break

            if save_sessions(updated_sessions):
                self.__sessions = updated_sessions
                difference = new_session.get_total_fee() - old_fee      # Only the extra fee is added
                if difference != 0:
                    self.store.add_payment("Coaching", difference, "Adjustment " + self.selected_id)
                self.request_refresh()
                self.status_label.config(text = f"Session {self.selected_id} updated.")
                self.clear_form()
        except ValueError as error:
            self.show_warning(str(error))

    # ---------- Delete ----------
    def delete_session(self):
        if self.selected_id == "":
            self.show_warning("Click a row in the table first.")
            return
        if self.ask_yes_no("Confirm", f"Delete session {self.selected_id}?"):     # Ask before deleting
            session = find_session(self.sessions, self.selected_id)
            if session is None:
                return self.show_warning("That session no longer exists.")
            updated_sessions = [
                item for item in self.sessions
                if item.get_session_id() != self.selected_id
            ]
            if save_sessions(updated_sessions):
                self.__sessions = updated_sessions
                self.store.add_payment("Coaching", -session.get_total_fee(), "Refund " + self.selected_id)
                self.request_refresh()
                self.status_label.config(text = f"Session {self.selected_id} deleted.")
                self.clear_form()

    # ---------- Search ----------
    def search_session(self):
        if self.search_entry.get().strip() == "":
            self.show_warning("Please type a keyword.")
            return
        results = search_sessions(self.sessions, self.search_var.get(), self.search_entry.get())
        self.show_records(results)
        self.status_label.config(text = f"{len(results)} record(s) found.")

    # ---------- Report ----------
    def show_report(self):
        """Open a new window showing hours worked and commission for each coach."""
        summary = build_coach_summary(self.sessions)
        if len(summary) == 0:
            self.show_info("Report", "There are no records yet.")
            return

        report = tk.Toplevel(self.frame)
        report.title("Coach Hours & Commission Report")
        report.configure(bg = BG_MAIN)
        holder = ttk.Frame(report, padding = 18)
        holder.pack()
        table = make_table(holder, ("Coach", "Hours", "Commission (RM)"), len(summary) + 1, (200, 100, 160))
        table.tag_configure("total", font = FONT_BOLD)

        total_hours = 0
        total_commission = 0
        for coach, values in summary.items():
            table.insert("", "end", values = (coach, values[0], f"{values[1]:.2f}"))
            total_hours += values[0]
            total_commission += values[1]
        table.insert("", "end", tags = ("total",), values = ("TOTAL", total_hours, f"{total_commission:.2f}"))
        ttk.Button(holder, text = "Close", style = "Primary.TButton", command = report.destroy).pack(pady = (12, 0))

# In main.py :  from coaching import CoachingTab
#               CoachingTab(self.notebook, self.store, self.refresh_all)