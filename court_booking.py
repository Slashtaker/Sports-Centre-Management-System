"""
Module 1: Facility & Court Booking Module
Author: LEE WEI CHERN
Description:
    Provides an interactive hourly visual calendar grid showing multi-sport
    venue availability broken down by Zone, Court Number, and Sport Type.
    Supports full record lifecycle management (Create, View/Search, Edit/Update,
    Cancel/Delete) plus KPI metrics and CSV export.
"""
import csv
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import filedialog, messagebox, ttk

from tkcalendar import DateEntry

# Shared UI helpers and settings
from Utils import (
    AMBER_BG,
    AMBER_TEXT,
    BORDER_GREY,
    BORDER_LIGHT,
    CARD_WHITE,
    DANGER_BG,
    DANGER_TEXT,
    FONT_BOLD,
    FONT_KPI,
    FONT_SMALL,
    FONT_TITLE,
    HEADER_BG,
    PAST_BG,
    PAST_TEXT,
    SKY_DARK,
    SKY_PRIMARY,
    SKY_SOFT,
    SUCCESS_BG,
    SUCCESS_HOVER,
    SUCCESS_TEXT,
    TEXT_MAIN,
    TEXT_MUTED,
    Tab,
    make_table,
    money,
    parse_id,
    set_choices,
    warn,
)

# Operating hours (08:00 to 21:00 start slots, closing at 22:00) and hourly rates
HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
RATES = {
    "Badminton": 20,
    "Futsal": 60,
    "Tennis": 80,
    "Swimming": 15,
}

# Venue master list: [Court Number, Court Name, Sport Type, Zone]
COURTS = [
    ["B1", "Badminton 1", "Badminton", "Zone A"],
    ["B2", "Badminton 2", "Badminton", "Zone A"],
    ["B3", "Badminton 3", "Badminton", "Zone A"],
    ["F1", "Futsal 1", "Futsal", "Zone B"],
    ["T1", "Tennis A", "Tennis", "Zone B"],
    ["P1", "Pool Lane 1", "Swimming", "Zone C"],
]


def get_court(name):
    """Look up a venue record by its display name."""
    for court in COURTS:
        if court[1] == name:
            return court
    return COURTS[0]


def get_court_by_id(court_id):
    """Look up a venue record by its court number/ID."""
    for court in COURTS:
        if court[0] == court_id:
            return court
    return COURTS[0]


def get_court_name(court_id):
    """Resolve a court number/ID (e.g. 'B1') to its display name."""
    for court in COURTS:
        if court[0] == court_id:
            return court[1]
    return ""


def format_slot_range(start_hour, duration_hours):
    """Format start hour and duration into a readable 'HH:00 - HH:00' range."""
    end_hour = int(start_hour) + int(duration_hours)
    return f"{int(start_hour):02d}:00 - {end_hour:02d}:00"


# Lightweight floating tooltip for schedule cells
class CellTooltip:
    """Borderless floating tooltip displaying detailed cell metadata on hover."""

    def __init__(self, root):
        self.root = root
        self.tip = None

    def show(self, widget, title, subtitle):
        """Display tooltip slightly below the hovered grid cell."""
        self.hide()
        if not widget.winfo_exists():
            return
        self.tip = tk.Toplevel(self.root)
        self.tip.wm_overrideredirect(True)
        try:
            self.tip.attributes("-topmost", True)
        except tk.TclError:
            pass

        x = widget.winfo_rootx() + 14
        y = widget.winfo_rooty() + widget.winfo_height() + 6
        self.tip.wm_geometry(f"+{x}+{y}")

        box = tk.Frame(
            self.tip,
            bg=HEADER_BG,
            padx=10,
            pady=7,
            highlightbackground="#334155",
            highlightthickness=1,
        )
        box.pack()
        tk.Label(box, text=title, bg=HEADER_BG, fg="white", font=FONT_BOLD, anchor="w").pack(anchor="w")
        tk.Label(
            box,
            text=subtitle,
            bg=HEADER_BG,
            fg="#CBD5E1",
            font=FONT_SMALL,
            anchor="w",
            justify="left",
        ).pack(anchor="w", pady=(2, 0))

    def hide(self, _event=None):
        """Destroy the floating tooltip if currently visible."""
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


# BookingTab UI (inherits from Utils.Tab)
class BookingTab(Tab):
    """Facility & Court Booking tab with visual hourly calendar grid and full CRUD."""

    def __init__(self, notebook, store, on_refresh):
        # Private encapsulated state dictionaries and active selection IDs
        self.__cell_info = {}
        self.__cell_widgets = {}
        self.__highlighted_booking_id = None
        self.__editing_booking_id = None

        self.book_date = tk.StringVar(value=store.today)
        self.zone_filter = tk.StringVar(value="All Zones")
        self.sport_filter = tk.StringVar(value="All Sports")
        self.court_num_filter = tk.StringVar(value="All Courts")
        self.search_name = tk.StringVar(value="")
        self.table_court_filter = tk.StringVar(value="All Courts")

        super().__init__(notebook, store, on_refresh, title="  Court Booking")
        self.tooltip = CellTooltip(self.frame)
        self.build_ui()

    @property
    def editing_booking_id(self):
        """Return the booking ID currently being edited, or None in create mode."""
        return self.__editing_booking_id

    @editing_booking_id.setter
    def editing_booking_id(self, value):
        """Update active edit mode state and toggle form action buttons."""
        self.__editing_booking_id = value
        if hasattr(self, "submit_btn"):
            if value is None:
                self.submit_btn.config(text="Book Now")
                self.cancel_edit_btn.grid_remove()
                self.edit_banner.config(text="")
            else:
                self.submit_btn.config(text=f"Save #{value}")
                self.cancel_edit_btn.grid()
                self.edit_banner.config(text=f"  EDITING BOOKING #{value} — Adjust fields and click Save #{value}  ")

    def selected_day(self):
        """Return currently selected calendar date in ISO 'YYYY-MM-DD' format."""
        if hasattr(self, "date_entry"):
            try:
                return self.date_entry.get_date().isoformat()
            except (ValueError, tk.TclError):
                pass
        return self.book_date.get()

    def is_slot_past(self, day, hour):
        """Check whether a given (date, start_hour) slot has already elapsed."""
        if day < self.store.today:
            return True
        if day == self.store.today and hour <= datetime.now().hour:
            return True
        return False

    def build_ui(self):
        """Construct the complete Facility & Court Booking user interface."""
        # Header Row
        header_row = ttk.Frame(self.frame)
        header_row.pack(fill="x", pady=(0, 8))
        ttk.Label(header_row, text="Facility & Court Booking Schedule", font=FONT_TITLE).pack(side="left")
        ttk.Label(
            header_row,
            text="08:00 - 22:00   |   Badminton RM 20/h • Futsal RM 60/h • Tennis RM 80/h • Pool RM 15/h",
            style="Muted.TLabel",
        ).pack(side="right", pady=(6, 0))

        # Top KPI Summary Cards
        kpi_row = ttk.Frame(self.frame)
        kpi_row.pack(fill="x", pady=(0, 10))
        for col_idx in range(4):
            kpi_row.columnconfigure(col_idx, weight=1, uniform="kpi")

        self.kpi_bookings_val, self.kpi_bookings_sub = self._make_kpi_card(
            kpi_row, 0, "BOOKINGS ON DATE", "0", "0 court-hours reserved", SKY_PRIMARY, (0, 6)
        )
        self.kpi_util_val, self.kpi_util_sub = self._make_kpi_card(
            kpi_row, 1, "COURT UTILIZATION", "0%", f"Across {len(COURTS)} active venues", "#10B981", (6, 6)
        )
        self.kpi_open_val, self.kpi_open_sub = self._make_kpi_card(
            kpi_row, 2, "AVAILABLE SLOTS", "84 hrs", "Remaining capacity", "#6366F1", (6, 6)
        )
        self.kpi_rev_val, self.kpi_rev_sub = self._make_kpi_card(
            kpi_row, 3, "DATE REVENUE", "RM 0.00", "Confirmed court rentals", "#F59E0B", (6, 0)
        )

        # Calendar & Multi-Dimensional Grid Breakdown Bar (Zone, Court No., Sport Type)
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Date:", font=FONT_BOLD).pack(side="left")

        ttk.Button(top, text="<", style="Ghost.TButton", width=3, command=lambda: self.shift_date(-1)).pack(side="left", padx=(4, 2))
        self.date_entry = DateEntry(
            top,
            textvariable=self.book_date,
            width=11,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.date_entry.set_date(date.fromisoformat(self.store.today))
        self.date_entry.pack(side="left", padx=2)
        self.date_entry.bind("<<DateEntrySelected>>", lambda _e: self._on_date_changed())
        ttk.Button(top, text=">", style="Ghost.TButton", width=3, command=lambda: self.shift_date(1)).pack(side="left", padx=(2, 4))
        ttk.Button(top, text="Today", style="Secondary.TButton", command=self.jump_today).pack(side="left", padx=(2, 10))

        self._patch_calendar_popup()

        # Breakdown Filters: Zone, Sport Type, Court Number
        zones = ["All Zones"] + sorted({c[3] for c in COURTS})
        sports = ["All Sports"] + sorted({c[2] for c in COURTS})
        court_nums = ["All Courts"] + [f"{c[0]} - {c[1]}" for c in COURTS]

        ttk.Label(top, text="Zone:", font=FONT_BOLD).pack(side="left")
        zone_box = ttk.Combobox(top, textvariable=self.zone_filter, values=zones, state="readonly", width=10)
        zone_box.pack(side="left", padx=(4, 8))
        zone_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(top, text="Sport:", font=FONT_BOLD).pack(side="left")
        sport_box = ttk.Combobox(top, textvariable=self.sport_filter, values=sports, state="readonly", width=11)
        sport_box.pack(side="left", padx=(4, 8))
        sport_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(top, text="Court No:", font=FONT_BOLD).pack(side="left")
        cnum_box = ttk.Combobox(top, textvariable=self.court_num_filter, values=court_nums, state="readonly", width=14)
        cnum_box.pack(side="left", padx=(4, 6))
        cnum_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Button(top, text="All", style="Ghost.TButton", command=self.reset_grid_filters).pack(side="left", padx=(2, 0))

        # Color Legend Badges on Right
        legend = ttk.Frame(top)
        legend.pack(side="right")
        self._add_legend_pill(legend, SUCCESS_BG, SUCCESS_TEXT, "Free")
        self._add_legend_pill(legend, "#BAE6FD", SKY_DARK, "Preview")
        self._add_legend_pill(legend, DANGER_BG, DANGER_TEXT, "Booked")
        self._add_legend_pill(legend, PAST_BG, PAST_TEXT, "Past")

        # Court Availability Grid Card
        grid_box = tk.Frame(
            self.frame,
            bg=CARD_WHITE,
            padx=10,
            pady=8,
            highlightbackground=BORDER_GREY,
            highlightthickness=1,
        )
        grid_box.pack(fill="x", pady=(2, 4))
        self.grid_frame = tk.Frame(grid_box, bg=CARD_WHITE)
        self.grid_frame.pack(anchor="w")

        self.selected_label = ttk.Label(self.frame, text="", style="Muted.TLabel")
        self.selected_label.pack(anchor="w", pady=(0, 4))

        # Booking Create / Edit Form Card
        form = ttk.LabelFrame(self.frame, text="Booking Details (Create / Edit)", padding=10)
        form.pack(fill="x", pady=4)

        self.court_box = self.add_dropdown(form, "Court", [court[1] for court in COURTS], 0, 15, 0)
        self.start_box = self.add_dropdown(form, "Start Hour", HOURS, 1, 7, 10)
        self.hours_box = self.add_dropdown(form, "Hours", [1, 2, 3, 4], 2, 6, 0)
        self.customer_box = self.add_dropdown(form, "Customer", [], 3, 23, None)

        price_box = tk.Frame(form, bg=CARD_WHITE)
        price_box.grid(row=0, column=4, rowspan=2, padx=14, sticky="w")
        self.price_label = ttk.Label(
            price_box,
            text="Total: RM 0.00",
            style="Card.TLabel",
            font=("Segoe UI", 12, "bold"),
            foreground=SKY_PRIMARY,
        )
        self.price_label.pack(anchor="w")
        self.discount_label = ttk.Label(
            price_box,
            text="Standard rate",
            style="CardMuted.TLabel",
        )
        self.discount_label.pack(anchor="w", pady=(2, 0))

        self.submit_btn = ttk.Button(form, text="Book Now", style="Primary.TButton", command=self.save_booking)
        self.submit_btn.grid(row=1, column=5, padx=(6, 4))

        self.cancel_edit_btn = ttk.Button(form, text="Cancel Edit", style="Ghost.TButton", command=self.exit_edit_mode)
        self.cancel_edit_btn.grid(row=1, column=6, padx=4)
        self.cancel_edit_btn.grid_remove()

        self.edit_banner = tk.Label(
            form,
            text="",
            bg=AMBER_BG,
            fg=AMBER_TEXT,
            font=("Segoe UI", 9, "bold"),
        )
        self.edit_banner.grid(row=0, column=5, columnspan=2, sticky="w", padx=6)

        # Summary, Search/Court Filter, Edit, Export & Cancel Booking Bar
        list_header = ttk.Frame(self.frame)
        list_header.pack(fill="x", pady=(10, 5))

        self.list_title = ttk.Label(list_header, text="Bookings on Selected Date", font=FONT_BOLD)
        self.list_title.pack(side="left")

        ttk.Label(list_header, text="Search Name:", font=FONT_BOLD).pack(side="left", padx=(14, 4))
        search_entry = ttk.Entry(list_header, textvariable=self.search_name, width=16)
        search_entry.pack(side="left")
        self.search_name.trace_add("write", lambda *_args: self.refresh_table())

        ttk.Label(list_header, text="Court:", font=FONT_BOLD).pack(side="left", padx=(8, 4))
        court_filter_box = ttk.Combobox(
            list_header,
            textvariable=self.table_court_filter,
            values=["All Courts"] + [court[1] for court in COURTS],
            state="readonly",
            width=13,
        )
        court_filter_box.pack(side="left")
        court_filter_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())

        ttk.Button(
            list_header,
            text="Clear",
            style="Secondary.TButton",
            command=self.clear_table_filters,
        ).pack(side="left", padx=(6, 0))

        ttk.Button(
            list_header,
            text="Cancel Selected",
            style="Danger.TButton",
            command=self.cancel_booking,
        ).pack(side="right")

        ttk.Button(
            list_header,
            text="Edit Selected",
            style="Secondary.TButton",
            command=self.start_edit_selected,
        ).pack(side="right", padx=(0, 6))

        ttk.Button(
            list_header,
            text="Export CSV",
            style="Ghost.TButton",
            command=self.export_csv,
        ).pack(side="right", padx=(0, 6))

        self.booking_table = make_table(
            self.frame,
            ("ID", "Court", "Zone", "Time", "Customer", "Paid"),
            4,
            [70, 150, 95, 160, 230, 130],
        )
        self.booking_table.bind("<<TreeviewSelect>>", self._on_table_select)
        self.booking_table.bind("<Double-1>", lambda _e: self.start_edit_selected())

    def _make_kpi_card(self, parent, col, title, default_val, default_sub, accent_color, padx):
        """Construct a left-accented KPI summary card."""
        outer = tk.Frame(
            parent,
            bg=CARD_WHITE,
            highlightbackground=BORDER_GREY,
            highlightthickness=1,
        )
        outer.grid(row=0, column=col, sticky="nsew", padx=padx)

        accent = tk.Frame(outer, bg=accent_color, width=4)
        accent.pack(side="left", fill="y")

        body = tk.Frame(outer, bg=CARD_WHITE, padx=12, pady=7)
        body.pack(side="left", fill="both", expand=True)

        tk.Label(body, text=title, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        val_lbl = tk.Label(body, text=default_val, bg=CARD_WHITE, fg=HEADER_BG, font=FONT_KPI)
        val_lbl.pack(anchor="w", pady=(1, 0))
        sub_lbl = tk.Label(body, text=default_sub, bg=CARD_WHITE, fg=TEXT_MUTED, font=FONT_SMALL)
        sub_lbl.pack(anchor="w")
        return val_lbl, sub_lbl

    def _add_legend_pill(self, parent, bg, fg, text):
        """Render a compact colored legend pill."""
        lbl = tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=("Segoe UI", 8, "bold"),
            padx=7,
            pady=2,
            highlightbackground=BORDER_LIGHT,
            highlightthickness=1,
        )
        lbl.pack(side="left", padx=(4, 0))

    def _patch_calendar_popup(self):
        """Prevent DateEntry dropdown from closing when clicking month/year arrows repeatedly."""
        cal = self.date_entry._calendar
        top_cal = self.date_entry._top_cal
        orig_focus_out = getattr(
            self.date_entry,
            "_on_focus_out_cal",
            getattr(self.date_entry, "_on_focus_out", None),
        )

        def _keep_cal_focus(_event=None):
            if top_cal.winfo_viewable():
                cal.after_idle(cal.focus_force)

        def _safe_focus_out(event):
            if top_cal.winfo_viewable():
                x, y = top_cal.winfo_pointerxy()
                wx, wy = top_cal.winfo_rootx(), top_cal.winfo_rooty()
                ww, wh = top_cal.winfo_width(), top_cal.winfo_height()
                if wx <= x <= wx + ww and wy <= y <= wy + wh:
                    cal.after_idle(cal.focus_force)
                    return
            if callable(orig_focus_out):
                orig_focus_out(event)
            else:
                top_cal.withdraw()

        for btn_name in ("_l_month", "_r_month", "_l_year", "_r_year"):
            btn = getattr(cal, btn_name, None)
            if btn is not None:
                btn.configure(takefocus=False)
                btn.bind("<ButtonRelease-1>", _keep_cal_focus, add="+")

        cal.bind("<<CalendarMonthChanged>>", _keep_cal_focus, add="+")
        top_cal.bind("<FocusOut>", _safe_focus_out)

    def shift_date(self, delta_days):
        """Move the selected calendar date forward or backward by delta_days."""
        current = self.date_entry.get_date()
        self.date_entry.set_date(current + timedelta(days=delta_days))
        self._on_date_changed()

    def jump_today(self):
        """Reset the calendar date selector back to today."""
        self.date_entry.set_date(date.fromisoformat(self.store.today))
        self._on_date_changed()

    def _on_date_changed(self):
        """Reset transient selection/edit state when switching dates."""
        self.__highlighted_booking_id = None
        self.editing_booking_id = None
        self.refresh()

    def reset_grid_filters(self):
        """Reset Zone, Sport Type, and Court Number grid filters to show all venues."""
        self.zone_filter.set("All Zones")
        self.sport_filter.set("All Sports")
        self.court_num_filter.set("All Courts")
        self.refresh()

    def add_dropdown(self, parent, label, values, col, width, default_idx):
        """Create a labeled read-only Combobox in the booking form."""
        ttk.Label(parent, text=label, style="CardBold.TLabel").grid(row=0, column=col, sticky="w", padx=6)
        box = ttk.Combobox(parent, values=values, state="readonly", width=width)
        box.grid(row=1, column=col, padx=6, pady=(3, 0))
        if default_idx is not None:
            box.current(default_idx)
        box.bind("<<ComboboxSelected>>", self._on_form_changed)
        return box

    def _on_form_changed(self, _event=None):
        """Recalculate price and update visual grid preview whenever form inputs change."""
        self.update_price()
        self.apply_grid_highlights()

    def filtered_courts(self):
        """Filter COURTS by selected Zone, Sport Type, and Court Number."""
        selected_zone = self.zone_filter.get()
        selected_sport = self.sport_filter.get()
        selected_cnum = self.court_num_filter.get()
        target_court_id = selected_cnum.split(" - ")[0].strip() if selected_cnum != "All Courts" else None

        result = []
        for court in COURTS:
            if selected_zone != "All Zones" and court[3] != selected_zone:
                continue
            if selected_sport != "All Sports" and court[2] != selected_sport:
                continue
            if target_court_id is not None and court[0] != target_court_id:
                continue
            result.append(court)
        return result if result else COURTS

    def cell_clicked(self, event):
        """Handle clicks on free (green) or booked (red) grid cells using match-case."""
        self.tooltip.hide()
        info = self.__cell_info.get(event.widget)
        if not info:
            return

        match info[0]:
            case "free":
                self.__highlighted_booking_id = None
                self.court_box.set(info[1])
                self.start_box.set(info[2])
                self.update_price()
                self.apply_grid_highlights()
                slot_txt = format_slot_range(info[2], self.hours_box.get())
                action_word = f"Save #{self.editing_booking_id}" if self.editing_booking_id else "Book Now"
                self.selected_label.config(
                    text=f"Selected Preview: {info[1]} ({slot_txt}). Choose hours & customer, then click {action_word}."
                )
            case "booked":
                booking_id = info[1]
                self.__highlighted_booking_id = booking_id
                if self.booking_table.exists(str(booking_id)):
                    self.booking_table.selection_set(str(booking_id))
                    self.booking_table.see(str(booking_id))
                self.apply_grid_highlights()
                self.selected_label.config(
                    text=f"Booking #{booking_id} highlighted. Click 'Edit Selected' to modify or 'Cancel Selected' to remove."
                )

    def _on_table_select(self, _event=None):
        """Highlight corresponding booked cells on the grid when a table row is selected."""
        selected = self.booking_table.selection()
        if not selected:
            return
        try:
            self.__highlighted_booking_id = int(selected[0])
        except ValueError:
            self.__highlighted_booking_id = None
        self.apply_grid_highlights()

    def update_kpis(self):
        """Compute and refresh the four top KPI summary cards for the selected date."""
        day = self.selected_day()
        day_bookings = [b for b in self.store.data["bookings"] if b["date"] == day]
        total_bookings = len(day_bookings)
        booked_hours = sum(int(b.get("hours", 1)) for b in day_bookings)
        total_capacity = len(COURTS) * len(HOURS)
        available_hours = max(0, total_capacity - booked_hours)
        utilization = (booked_hours / total_capacity * 100) if total_capacity else 0.0
        revenue = sum(float(b.get("paid", 0.0)) for b in day_bookings)

        self.kpi_bookings_val.config(text=str(total_bookings))
        self.kpi_bookings_sub.config(text=f"{booked_hours} court-hours reserved")

        self.kpi_util_val.config(text=f"{utilization:.1f}%")
        self.kpi_util_sub.config(text=f"{booked_hours} / {total_capacity} total slots")

        self.kpi_open_val.config(text=f"{available_hours} hrs")
        self.kpi_open_sub.config(text=f"Across {len(COURTS)} venues on {day}")

        self.kpi_rev_val.config(text=money(revenue))
        self.kpi_rev_sub.config(text="Confirmed court rentals")

    def draw_grid(self):
        """Render the hourly court availability calendar grid for filtered venues."""
        self.tooltip.hide()
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.__cell_info.clear()
        self.__cell_widgets.clear()
        day = self.selected_day()

        tk.Label(
            self.grid_frame,
            text="Court No / Venue (Zone)",
            bg="#E2E8F0",
            fg="#334155",
            font=("Segoe UI", 9, "bold"),
            width=23,
            height=2,
        ).grid(row=0, column=0, padx=1, pady=1)

        for col, hour in enumerate(HOURS, start=1):
            tk.Label(
                self.grid_frame,
                text=f"{hour:02d}:00",
                bg="#E2E8F0",
                fg="#334155",
                font=("Segoe UI", 9, "bold"),
                width=7,
                height=2,
            ).grid(row=0, column=col, padx=1, pady=1)

        visible_courts = self.filtered_courts()
        for row, court in enumerate(visible_courts, start=1):
            zone_short = court[3].replace("Zone ", "Z-")
            tk.Label(
                self.grid_frame,
                text=f"{court[0]} • {court[1]} ({zone_short})",
                bg="#F8FAFC",
                fg=TEXT_MAIN,
                font=("Segoe UI", 9, "bold"),
                width=23,
                height=2,
                anchor="w",
                padx=8,
            ).grid(row=row, column=0, padx=1, pady=1)

            for col, hour in enumerate(HOURS, start=1):
                booking = self.store.find_booking(court[0], day, hour)
                is_past = self.is_slot_past(day, hour)

                if booking is not None:
                    cust_full = self.store.member_name(booking["member"])
                    label_text = cust_full.split(" ")[0] if booking["start"] == hour else "•••"
                    cell = tk.Label(
                        self.grid_frame,
                        text=label_text,
                        bg=DANGER_BG,
                        fg=DANGER_TEXT,
                        font=("Segoe UI", 9, "bold"),
                        width=7,
                        height=2,
                        cursor="hand2",
                    )
                    cell.bind("<Button-1>", self.cell_clicked)

                    plan_name, _, _ = self.store.member_plan_status(booking["member"])
                    slot_range = format_slot_range(booking["start"], booking["hours"])
                    tip_title = f"Booking #{booking['id']} • {cust_full}"
                    tip_sub = (
                        f"Venue: {court[0]} - {court[1]} ({court[3]})\n"
                        f"Time: {slot_range} ({booking['hours']}h)\n"
                        f"Plan: {plan_name}  |  Paid: {money(booking['paid'])}"
                    )
                    cell.bind("<Enter>", lambda _e, w=cell, t=tip_title, s=tip_sub: self.tooltip.show(w, t, s))
                    cell.bind("<Leave>", self.tooltip.hide)

                    self.__cell_info[cell] = ["booked", booking["id"], court[1], hour]
                    self.__cell_widgets[(court[1], hour)] = (cell, "booked", booking["id"])

                elif is_past:
                    cell = tk.Label(
                        self.grid_frame,
                        text="—",
                        bg=PAST_BG,
                        fg=PAST_TEXT,
                        font=("Segoe UI", 9),
                        width=7,
                        height=2,
                    )
                    self.__cell_widgets[(court[1], hour)] = (cell, "past", None)

                else:
                    cell = tk.Label(
                        self.grid_frame,
                        text="",
                        bg=SUCCESS_BG,
                        fg=SUCCESS_TEXT,
                        font=("Segoe UI", 9),
                        width=7,
                        height=2,
                        cursor="hand2",
                    )
                    cell.bind("<Button-1>", self.cell_clicked)
                    tip_title = f"{court[0]} - {court[1]} ({court[3]})"
                    tip_sub = f"Slot: {hour:02d}:00 - {hour + 1:02d}:00\nRate: {money(RATES[court[2]])}/hr • Click to select"
                    cell.bind("<Enter>", lambda _e, w=cell, t=tip_title, s=tip_sub, c=court[1], h=hour: self._on_free_enter(w, t, s, c, h))
                    cell.bind("<Leave>", lambda _e, c=court[1], h=hour: self._on_free_leave(c, h))

                    self.__cell_info[cell] = ["free", court[1], hour]
                    self.__cell_widgets[(court[1], hour)] = (cell, "free", None)

                cell.grid(row=row, column=col, padx=1, pady=1)

        self.apply_grid_highlights()

    def _get_preview_slots(self):
        """Return a set of (court_name, hour) tuples matching current form selection."""
        try:
            court_name = self.court_box.get()
            start = int(self.start_box.get())
            hrs = int(self.hours_box.get())
        except (ValueError, tk.TclError):
            return set()
        return {(court_name, h) for h in range(start, start + hrs)}

    def apply_grid_highlights(self):
        """Synchronize preview highlights and selected booking borders across grid cells."""
        preview_slots = self._get_preview_slots()
        for (court_name, hour), (cell, state, booking_id) in self.__cell_widgets.items():
            if not cell.winfo_exists():
                continue
            if state == "free":
                if (court_name, hour) in preview_slots:
                    cell.config(
                        bg="#BAE6FD",
                        fg=SKY_DARK,
                        text="✓",
                        font=("Segoe UI", 9, "bold"),
                        highlightbackground=SKY_PRIMARY,
                        highlightthickness=1,
                    )
                else:
                    cell.config(
                        bg=SUCCESS_BG,
                        fg=SUCCESS_TEXT,
                        text="",
                        font=("Segoe UI", 9),
                        highlightthickness=0,
                    )
            elif state == "booked":
                if self.editing_booking_id is not None and booking_id == self.editing_booking_id:
                    cell.config(
                        bg=AMBER_BG,
                        fg=AMBER_TEXT,
                        highlightbackground="#D97706",
                        highlightthickness=2,
                    )
                elif self.__highlighted_booking_id is not None and booking_id == self.__highlighted_booking_id:
                    cell.config(
                        bg="#FCA5A5",
                        fg=DANGER_TEXT,
                        highlightbackground="#991B1B",
                        highlightthickness=2,
                    )
                else:
                    cell.config(
                        bg=DANGER_BG,
                        fg=DANGER_TEXT,
                        highlightthickness=0,
                    )

    def _on_free_enter(self, widget, title, subtitle, court_name, hour):
        """Show tooltip and hover tint when entering a free cell."""
        self.tooltip.show(widget, title, subtitle)
        if (court_name, hour) not in self._get_preview_slots():
            widget.config(bg=SUCCESS_HOVER)

    def _on_free_leave(self, _court_name, _hour):
        """Hide tooltip and restore cell highlight state when leaving a free cell."""
        self.tooltip.hide()
        self.apply_grid_highlights()

    def calculate_price(self):
        """Compute total booking fee after applying any active member discount."""
        court = get_court(self.court_box.get())
        hrs = int(self.hours_box.get())
        discount = self.store.member_discount(parse_id(self.customer_box.get()))
        return round(RATES[court[2]] * hrs * (1 - discount), 2)

    def update_price(self, _event=None):
        """Refresh the live price readout and member discount indicator."""
        if not self.customer_box.get():
            return
        try:
            total = self.calculate_price()
        except ValueError:
            return
        self.price_label.config(text="Total: " + money(total))

        member_id = parse_id(self.customer_box.get())
        plan_name, rate, active = self.store.member_plan_status(member_id)
        if member_id == 0:
            self.discount_label.config(text="Walk-in guest • Standard rate", foreground=TEXT_MUTED)
        elif not active:
            self.discount_label.config(text=f"{plan_name} expired • 0% discount", foreground=AMBER_TEXT)
        elif rate > 0:
            self.discount_label.config(text=f"{plan_name} • {int(rate * 100)}% member discount", foreground=SUCCESS_TEXT)
        else:
            self.discount_label.config(text=f"{plan_name} • Standard rate", foreground=TEXT_MUTED)

    def has_slot_conflict(self, court_id, day, start, hrs, ignore_booking_id=None):
        """Scan requested consecutive hours using a while loop to detect overlaps."""
        hour = start
        end = start + hrs
        while hour < end:
            if self.store.find_booking(court_id, day, hour, ignore_booking_id=ignore_booking_id) is not None:
                return True
            hour += 1
        return False

    def start_edit_selected(self):
        """Load the currently selected booking record into the form for editing."""
        selected = self.booking_table.selection()
        if not selected:
            return self.show_warning("Select a booking in the table (or click a red cell) first.")

        booking_id = int(selected[0])
        for booking in self.store.data["bookings"]:
            if booking["id"] == booking_id:
                self.editing_booking_id = booking_id
                self.__highlighted_booking_id = booking_id
                court_name = get_court_name(booking["court"]) or COURTS[0][1]
                if court_name not in list(self.court_box["values"]):
                    set_choices(self.court_box, [c[1] for c in COURTS])
                self.court_box.set(court_name)
                self.start_box.set(booking["start"])
                self.hours_box.set(booking["hours"])

                cust_label = f"{booking['member']} - {self.store.member_name(booking['member'])}"
                if cust_label in list(self.customer_box["values"]):
                    self.customer_box.set(cust_label)
                self.update_price()
                self.apply_grid_highlights()
                self.selected_label.config(
                    text=f"Editing Booking #{booking_id}: adjust Court, Start Hour, Hours, or Customer and click Save #{booking_id}."
                )
                return

    def exit_edit_mode(self):
        """Cancel active booking edit mode and restore default Create mode."""
        self.editing_booking_id = None
        self.apply_grid_highlights()
        self.selected_label.config(
            text="Edit cancelled. Click any green cell to preview a time slot, or hover/click a red cell for details."
        )

    def save_booking(self):
        """Validate inputs and either create a new booking or update an existing booking."""
        day = self.selected_day()
        if day < self.store.today:
            return self.show_warning("You cannot book or edit a date in the past.")

        try:
            court = get_court(self.court_box.get())
            start = int(self.start_box.get())
            hrs = int(self.hours_box.get())
            member_id = parse_id(self.customer_box.get())
        except (ValueError, tk.TclError):
            return self.show_warning("Please select valid court, hour, duration, and customer values.")

        if self.is_slot_past(day, start):
            return self.show_warning("That start hour has already passed today.")

        if start + hrs > 22:
            return self.show_warning("Bookings must end by 22:00.")

        if self.has_slot_conflict(court[0], day, start, hrs, ignore_booking_id=self.editing_booking_id):
            return self.show_warning("That time overlaps an existing booking.")

        price = self.calculate_price()
        slot_range = format_slot_range(start, hrs)

        if self.editing_booking_id is not None:
            bid = self.editing_booking_id
            self.store.update_booking(bid, court[0], day, start, hrs, member_id, price)
            self.editing_booking_id = None
            self.show_info("Booking Updated", f"Booking #{bid} updated to {court[1]} on {day} ({slot_range}).\nNew Total: {money(price)}")
        else:
            bid = self.store.create_booking(court[0], day, start, hrs, member_id, price)
            self.show_info("Booked", f"Booking #{bid}: {court[1]} booked on {day} ({slot_range}).\nPaid: {money(price)}")

        self.on_refresh()

    def cancel_booking(self):
        """Delete the selected booking record and refund its paid amount."""
        selected = self.booking_table.selection()
        if not selected:
            return self.show_warning("Select a booking in the table first.")

        booking_id = int(selected[0])
        for booking in self.store.data["bookings"]:
            if booking["id"] == booking_id:
                if messagebox.askyesno("Cancel booking", f"Cancel booking #{booking_id} and refund {money(booking['paid'])}?"):
                    self.__highlighted_booking_id = None
                    if self.editing_booking_id == booking_id:
                        self.editing_booking_id = None
                    self.store.cancel_booking(booking_id)
                    self.on_refresh()
                return

    def clear_table_filters(self):
        """Reset bottom table search keyword and court dropdown filter."""
        self.search_name.set("")
        self.table_court_filter.set("All Courts")
        self.refresh_table()

    def _get_filtered_day_bookings(self):
        """Return (selected_day, filtered_sorted_records) for the bottom table and CSV export."""
        day = self.selected_day()
        keyword = self.search_name.get().strip().lower()
        selected_court = self.table_court_filter.get()

        filtered = []
        for booking in self.store.data["bookings"]:
            if booking["date"] != day:
                continue

            court_rec = get_court_by_id(booking["court"])
            court_name = court_rec[1] if court_rec[0] == booking["court"] else booking["court"]
            zone_name = court_rec[3] if court_rec[0] == booking["court"] else "-"

            if selected_court != "All Courts" and court_name != selected_court:
                continue

            customer_name = self.store.member_name(booking["member"])
            if keyword and keyword not in customer_name.lower():
                continue

            filtered.append((booking, court_name, zone_name, customer_name))

        filtered.sort(key=lambda item: item[0]["start"])
        return day, filtered

    def export_csv(self):
        """Export the filtered daily schedule table to a CSV file."""
        day, filtered = self._get_filtered_day_bookings()
        if not filtered:
            return self.show_warning(f"There are no bookings on {day} to export.")

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"bookings_{day}.csv",
            title="Export Daily Bookings",
        )
        if not filepath:
            return

        try:
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Booking ID", "Date", "Court", "Zone", "Time", "Customer", "Paid (RM)"])
                for booking, court_name, zone_name, customer_name in filtered:
                    writer.writerow([
                        booking["id"],
                        day,
                        court_name,
                        zone_name,
                        format_slot_range(booking["start"], booking["hours"]),
                        customer_name,
                        f"{booking['paid']:.2f}",
                    ])
            self.show_info("Exported", f"Saved {len(filtered)} booking(s) to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Failed to export CSV file:\n{exc}")

    def refresh_table(self):
        """Rebuild the bottom daily bookings Treeview table."""
        self.clear_table(self.booking_table)

        day, filtered = self._get_filtered_day_bookings()
        self.list_title.config(text=f"Bookings on {day} ({len(filtered)})")

        for idx, (booking, court_name, zone_name, customer_name) in enumerate(filtered):
            tag = "even" if idx % 2 == 0 else "odd"
            values = (
                booking["id"],
                court_name,
                zone_name,
                format_slot_range(booking["start"], booking["hours"]),
                customer_name,
                money(booking["paid"]),
            )
            self.booking_table.insert("", "end", iid=str(booking["id"]), values=values, tags=(tag,))

    def refresh(self):
        """Refresh KPIs, visual calendar grid, form choices, and daily bookings table."""
        self.update_kpis()
        self.draw_grid()
        if self.editing_booking_id is None:
            self.selected_label.config(
                text="Tip: Filter grid by Zone, Sport, or Court No. Click green cells to preview & book, or red cells to edit/cancel."
            )
        set_choices(self.court_box, [court[1] for court in self.filtered_courts()])
        set_choices(self.customer_box, self.store.member_choices())
        self.update_price()
        self.apply_grid_highlights()
        self.refresh_table()
