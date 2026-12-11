"""
Module 1: Facility & Court Booking Module
Author: LEE WEI CHERN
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
)

# Operating hours (08:00 to 21:00 start slots, closing at 22:00) and hourly rates
HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
RATES = {
    "Badminton": 20,
    "Tennis": 80,
}

# Venue master list: [Court Number, Court Name, Sport Type, Zone]
COURTS = [
    ["B1", "Badminton 1", "Badminton", "Zone A"],
    ["B2", "Badminton 2", "Badminton", "Zone A"],
    ["B3", "Badminton 3", "Badminton", "Zone A"],
    ["T1", "Tennis A", "Tennis", "Zone B"],
    ["T2", "Tennis B", "Tennis", "Zone B"],
]


def get_court(name):
    """Look up a venue record by its display name."""
    for court in COURTS:
        if court[1] == name:
            return court
    return COURTS[0]


def get_court_by_id(court_id):
    """Look up a venue record by its court number/ID, or return None if unknown."""
    for court in COURTS:
        if court[0] == court_id:
            return court
    return None


def get_court_name(court_id):
    """Resolve a court number/ID (e.g. 'B1') to its display name."""
    court = get_court_by_id(court_id)
    return court[1] if court is not None else ""


def format_slot_range(start_hour, duration_hours):
    """Format start hour and duration into a readable 'HH:00 - HH:00' range."""
    end_hour = int(start_hour) + int(duration_hours)
    return f"{int(start_hour):02d}:00 - {end_hour:02d}:00"


# Lightweight floating tooltip with viewport overflow protection
class CellTooltip:
    """Borderless floating tooltip displaying detailed cell metadata on hover."""

    def __init__(self, root):
        self.root = root
        self.tip = None

    def show(self, widget, title, subtitle):
        """Display tooltip near the hovered grid cell without clipping off-screen."""
        self.hide()
        if not widget.winfo_exists():
            return
        self.tip = tk.Toplevel(self.root)
        self.tip.wm_overrideredirect(True)
        try:
            self.tip.attributes("-topmost", True)
        except tk.TclError:
            pass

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

        # Measure rendered tooltip size and clamp/flip inside screen bounds
        self.tip.update_idletasks()
        tip_w = self.tip.winfo_reqwidth()
        tip_h = self.tip.winfo_reqheight()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        wx = widget.winfo_rootx()
        wy = widget.winfo_rooty()
        ww = widget.winfo_width()
        wh = widget.winfo_height()

        x = wx + 14
        y = wy + wh + 6

        if x + tip_w > screen_w - 12:
            x = wx + ww - tip_w - 6
        if y + tip_h > screen_h - 12:
            y = wy - tip_h - 6

        x = max(8, min(x, screen_w - tip_w - 8))
        y = max(8, min(y, screen_h - tip_h - 8))
        self.tip.wm_geometry(f"+{x}+{y}")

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
        self.form_date = tk.StringVar(value=store.today)
        self.zone_filter = tk.StringVar(value="All Zones")
        self.sport_filter = tk.StringVar(value="All Sports")
        self.court_num_filter = tk.StringVar(value="All Courts")
        self.search_name = tk.StringVar(value="")
        self.table_court_filter = tk.StringVar(value="All Courts")

        super().__init__(notebook, store, on_refresh, title="  Court Booking")
        self.tooltip = CellTooltip(self.frame)
        self._ctx_menu = None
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
                self.edit_banner.grid_remove()
                self.edit_banner.config(text="")
            else:
                self.submit_btn.config(text=f"Save #{value}")
                self.cancel_edit_btn.grid()
                self.edit_banner.config(text=f"  EDITING #{value} — Adjust date/slot & Save  ")
                self.edit_banner.grid()

    def selected_day(self):
        """Return currently viewed calendar date in ISO 'YYYY-MM-DD' format."""
        if hasattr(self, "date_entry"):
            try:
                return self.date_entry.get_date().isoformat()
            except (ValueError, tk.TclError):
                pass
        return self.book_date.get()

    def form_selected_day(self):
        """Return currently selected booking form date in ISO 'YYYY-MM-DD' format."""
        if hasattr(self, "form_date_entry"):
            try:
                return self.form_date_entry.get_date().isoformat()
            except (ValueError, tk.TclError):
                pass
        return self.form_date.get()

    def is_slot_past(self, day, hour):
        """Check whether a given (date, start_hour) slot has already elapsed."""
        if day < self.store.today:
            return True
        if day == self.store.today and int(hour) <= datetime.now().hour:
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
            text="08:00 - 22:00   |   Badminton RM 20/h • Tennis RM 80/h",
            style="Muted.TLabel",
        ).pack(side="right", pady=(6, 0))

        # Top KPI Summary Cards
        kpi_row = ttk.Frame(self.frame)
        kpi_row.pack(fill="x", pady=(0, 10))
        for col_idx in range(4):
            kpi_row.columnconfigure(col_idx, weight=1, uniform="kpi")

        total_cap = len(COURTS) * len(HOURS)
        self.kpi_bookings_val, self.kpi_bookings_sub = self._make_kpi_card(
            kpi_row, 0, "BOOKINGS ON DATE", "0", "0 court-hours reserved", SKY_PRIMARY, (0, 6)
        )
        self.kpi_util_val, self.kpi_util_sub = self._make_kpi_card(
            kpi_row, 1, "COURT UTILIZATION", "0%", f"Across {len(COURTS)} active venues", "#10B981", (6, 6)
        )
        self.kpi_open_val, self.kpi_open_sub = self._make_kpi_card(
            kpi_row, 2, "AVAILABLE SLOTS", f"{total_cap} hrs", "Remaining bookable capacity", "#6366F1", (6, 6)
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

        self._patch_calendar_popup(self.date_entry)

        # Breakdown Filters: Zone, Sport Type, Court Number
        zones = ["All Zones"] + sorted({c[3] for c in COURTS})
        sports = ["All Sports"] + sorted({c[2] for c in COURTS})
        court_nums = ["All Courts"] + [f"{c[0]} - {c[1]}" for c in COURTS]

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
        self.grid_frame.pack(fill="x")

        self.selected_label = ttk.Label(self.frame, text="", style="Muted.TLabel")
        self.selected_label.pack(anchor="w", pady=(0, 4))

        # Booking Create / Edit Form Card
        form = ttk.LabelFrame(self.frame, text="Booking Details (Create / Edit / Reschedule)", padding=10)
        form.pack(fill="x", pady=4)

        ttk.Label(form, text="Booking Date", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        self.form_date_entry = DateEntry(
            form,
            textvariable=self.form_date,
            width=11,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.form_date_entry.set_date(date.fromisoformat(self.store.today))
        self.form_date_entry.grid(row=1, column=0, padx=6, pady=(3, 0), sticky="w")
        self.form_date_entry.bind("<<DateEntrySelected>>", lambda _e: self._on_form_date_changed())
        self._patch_calendar_popup(self.form_date_entry)

        self.court_box = self.add_dropdown(form, "Court", [court[1] for court in COURTS], 1, 13, 0)
        self.start_box = self.add_dropdown(form, "Start Hour", HOURS, 2, 6, 10)
        self.hours_box = self.add_dropdown(form, "Hours", [1, 2, 3, 4], 3, 5, 0)
        self.customer_box = self.add_dropdown(form, "Customer", [], 4, 20, None)

        price_box = tk.Frame(form, bg=CARD_WHITE)
        price_box.grid(row=0, column=5, rowspan=2, padx=12, sticky="w")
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
        self.discount_label.pack(anchor="w", pady=(1, 0))
        self.conflict_label = ttk.Label(
            price_box,
            text="",
            style="Card.TLabel",
            font=("Segoe UI", 8, "bold"),
        )
        self.conflict_label.pack(anchor="w", pady=(2, 0))

        self.edit_banner = tk.Label(
            form,
            text="",
            bg=AMBER_BG,
            fg=AMBER_TEXT,
            font=("Segoe UI", 8, "bold"),
            padx=4,
            pady=1,
        )
        self.edit_banner.grid(row=0, column=6, columnspan=2, sticky="w", padx=6)
        self.edit_banner.grid_remove()

        self.submit_btn = ttk.Button(form, text="Book Now", style="Primary.TButton", command=self.save_booking)
        self.submit_btn.grid(row=1, column=6, padx=(6, 4))

        self.cancel_edit_btn = ttk.Button(form, text="Cancel Edit", style="Ghost.TButton", command=self.exit_edit_mode)
        self.cancel_edit_btn.grid(row=1, column=7, padx=4)
        self.cancel_edit_btn.grid_remove()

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
        self.booking_table.bind("<Button-3>", self._on_table_right_click)
        self.booking_table.bind("<Button-2>", self._on_table_right_click)
        self.booking_table.bind("<Delete>", lambda _e: self.cancel_booking())

        # Pressing Escape cancels active edit mode
        top_win = self.frame.winfo_toplevel()
        top_win.bind("<Escape>", self._on_escape_key, add="+")

    def _on_escape_key(self, _event=None):
        """Exit edit mode cleanly when pressing Escape."""
        if self.editing_booking_id is not None:
            self.exit_edit_mode()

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

    def _patch_calendar_popup(self, entry_widget):
        """Prevent DateEntry dropdown from closing when clicking month/year arrows repeatedly."""
        cal = entry_widget._calendar
        top_cal = entry_widget._top_cal
        orig_focus_out = getattr(
            entry_widget,
            "_on_focus_out_cal",
            getattr(entry_widget, "_on_focus_out", None),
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
        """Move the viewed calendar date forward or backward by delta_days."""
        current = self.date_entry.get_date()
        self.date_entry.set_date(current + timedelta(days=delta_days))
        self._on_date_changed()

    def jump_today(self):
        """Reset the calendar date selector back to today."""
        self.date_entry.set_date(date.fromisoformat(self.store.today))
        self._on_date_changed()

    def _on_date_changed(self):
        """Sync form date when creating; preserve edit mode so users can browse dates to reschedule."""
        if self.editing_booking_id is None:
            self.__highlighted_booking_id = None
            try:
                self.form_date_entry.set_date(self.date_entry.get_date())
            except (ValueError, tk.TclError):
                pass
        self.refresh()
        if self.editing_booking_id is not None:
            self.selected_label.config(
                text=(
                    f"Editing Booking #{self.editing_booking_id} (target date: {self.form_selected_day()}). "
                    f"Click any green cell on {self.selected_day()} to reschedule here, or adjust Booking Date in the form."
                )
            )

    def _on_form_date_changed(self):
        """Sync the calendar grid to the newly chosen form date and re-validate live conflicts."""
        try:
            chosen = self.form_date_entry.get_date()
            self.date_entry.set_date(chosen)
        except (ValueError, tk.TclError):
            pass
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
        """Recalculate price, run real-time conflict check, and update visual grid preview."""
        self.update_price()
        self.update_conflict_indicator()
        self.apply_grid_highlights()

    def filtered_courts(self):
        """Filter COURTS by selected Zone, Sport Type, and Court Number (may return empty list)."""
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
        return result

    def _select_slot_in_form(self, court_name, start_hour, duration=None):
        """Populate booking form with a clicked (date, court, hour, optional duration) slot."""
        try:
            self.form_date_entry.set_date(date.fromisoformat(self.selected_day()))
        except (ValueError, tk.TclError):
            pass
        self.court_box.set(court_name)
        self.start_box.set(start_hour)
        if duration is not None:
            self.hours_box.set(duration)
        self._on_form_changed()
        slot_txt = format_slot_range(start_hour, self.hours_box.get())
        action_word = f"Save #{self.editing_booking_id}" if self.editing_booking_id else "Book Now"
        self.selected_label.config(
            text=f"Selected Preview: {court_name} on {self.form_selected_day()} ({slot_txt}). Click {action_word} to confirm."
        )

    def cell_clicked(self, event):
        """Handle left-clicks on free (green) or booked (red/amber) grid cells using match-case."""
        self.tooltip.hide()
        info = self.__cell_info.get(event.widget)
        if not info:
            return

        match info[0]:
            case "free":
                self.__highlighted_booking_id = None
                self._select_slot_in_form(info[1], info[2])
            case "booked":
                booking_id, court_name, hour = info[1], info[2], info[3]
                # Allow shifting start time onto own cells while editing
                if self.editing_booking_id == booking_id and not self.is_slot_past(self.selected_day(), hour):
                    self._select_slot_in_form(court_name, hour)
                    return

                self.__highlighted_booking_id = booking_id
                if self.booking_table.exists(str(booking_id)):
                    self.booking_table.selection_set(str(booking_id))
                    self.booking_table.see(str(booking_id))
                self.apply_grid_highlights()
                self.selected_label.config(
                    text=f"Booking #{booking_id} highlighted. Right-click the cell or use Edit / Cancel Selected below."
                )

    def _show_popup_menu(self, menu, event):
        """Open a context menu cleanly at the pointer location."""
        self.tooltip.hide()
        if self._ctx_menu is not None:
            try:
                self._ctx_menu.unpost()
            except tk.TclError:
                pass
        self._ctx_menu = menu
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _on_booked_right_click(self, event, booking_id):
        """Open right-click context menu for a booked grid cell."""
        booking = self._find_booking_by_id(booking_id)
        if booking is None:
            return

        self.__highlighted_booking_id = booking_id
        if self.booking_table.exists(str(booking_id)):
            self.booking_table.selection_set(str(booking_id))
            self.booking_table.see(str(booking_id))
        self.apply_grid_highlights()

        is_past = self.is_slot_past(booking["date"], booking["start"])
        cust_name = self.store.member_name(booking["member"])
        slot_range = format_slot_range(booking["start"], booking["hours"])

        menu = tk.Menu(self.frame, tearoff=0)
        menu.add_command(
            label=f"Booking #{booking_id} • {cust_name} ({slot_range})",
            state="disabled",
        )
        menu.add_separator()
        if is_past:
            menu.add_command(label="Past booking (locked)", state="disabled")
        else:
            menu.add_command(
                label=f"Edit / Reschedule #{booking_id}",
                command=lambda bid=booking_id: self.start_edit_selected(bid),
            )
            menu.add_command(
                label=f"Cancel & Refund ({money(booking['paid'])})",
                command=lambda bid=booking_id: self.cancel_booking(bid),
            )
        self._show_popup_menu(menu, event)

    def _on_free_right_click(self, event, court_name, hour):
        """Open right-click quick-duration menu for a free grid cell."""
        court = get_court(court_name)
        day = self.selected_day()

        menu = tk.Menu(self.frame, tearoff=0)
        menu.add_command(
            label=f"{court[0]} • {court_name} ({hour:02d}:00)",
            state="disabled",
        )
        menu.add_separator()
        for hrs in (1, 2, 3, 4):
            valid_span = (
                hour + hrs <= 22
                and not self.has_slot_conflict(court[0], day, hour, hrs, ignore_booking_id=self.editing_booking_id)
            )
            slot_txt = format_slot_range(hour, hrs)
            menu.add_command(
                label=f"Select {hrs}h ({slot_txt})",
                state="normal" if valid_span else "disabled",
                command=lambda c=court_name, h=hour, d=hrs: self._select_slot_in_form(c, h, d),
            )
        self._show_popup_menu(menu, event)

    def _on_table_right_click(self, event):
        """Open right-click context menu on a bottom bookings table row."""
        row_id = self.booking_table.identify_row(event.y)
        if not row_id:
            return
        self.booking_table.selection_set(row_id)
        try:
            booking_id = int(row_id)
        except ValueError:
            return
        self._on_booked_right_click(event, booking_id)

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

    def _find_booking_by_id(self, booking_id):
        """Locate a booking dictionary in store.data by integer ID."""
        for booking in self.store.data["bookings"]:
            if booking["id"] == booking_id:
                return booking
        return None

    def update_kpis(self):
        """Compute and refresh KPI cards while excluding already-past slots from available capacity."""
        day = self.selected_day()
        active_court_ids = {c[0] for c in COURTS}
        day_bookings = [b for b in self.store.data["bookings"] if b["date"] == day]
        active_bookings = [b for b in day_bookings if b["court"] in active_court_ids]

        booked_slots = 0
        past_unbooked_slots = 0
        available_slots = 0

        for court in COURTS:
            for hour in HOURS:
                if self.store.find_booking(court[0], day, hour) is not None:
                    booked_slots += 1
                elif self.is_slot_past(day, hour):
                    past_unbooked_slots += 1
                else:
                    available_slots += 1

        total_capacity = len(COURTS) * len(HOURS)
        utilization = (booked_slots / total_capacity * 100) if total_capacity else 0.0
        revenue = sum(float(b.get("paid", 0.0)) for b in day_bookings)

        self.kpi_bookings_val.config(text=str(len(active_bookings)))
        self.kpi_bookings_sub.config(text=f"{booked_slots} court-hours reserved")

        self.kpi_util_val.config(text=f"{utilization:.1f}%")
        self.kpi_util_sub.config(text=f"{booked_slots} / {total_capacity} daily slots")

        self.kpi_open_val.config(text=f"{available_slots} hrs")
        if past_unbooked_slots > 0:
            self.kpi_open_sub.config(text=f"{past_unbooked_slots} past hrs closed • {day}")
        else:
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

        visible_courts = self.filtered_courts()
        if not visible_courts:
            empty = tk.Frame(self.grid_frame, bg=CARD_WHITE, pady=24)
            empty.pack(fill="x")
            tk.Label(
                empty,
                text="No courts match the current Zone / Sport / Court filters.",
                bg=CARD_WHITE,
                fg=TEXT_MUTED,
                font=FONT_BOLD,
            ).pack()
            ttk.Button(
                empty,
                text="Show All Courts",
                style="Secondary.TButton",
                command=self.reset_grid_filters,
            ).pack(pady=(8, 0))
            return

        now_hour = datetime.now().hour
        is_today = day == self.store.today

        tk.Label(
            self.grid_frame,
            text="Court No / Venue (Zone)",
            bg="#E2E8F0",
            fg="#334155",
            font=("Segoe UI", 9, "bold"),
            width=24,
            height=2,
        ).grid(row=0, column=0, padx=1, pady=1, sticky="ew")

        for col, hour in enumerate(HOURS, start=1):
            is_now_col = is_today and hour == now_hour
            hdr_bg = SKY_SOFT if is_now_col else "#E2E8F0"
            hdr_fg = SKY_DARK if is_now_col else "#334155"
            hdr_txt = f"• {hour:02d}:00" if is_now_col else f"{hour:02d}:00"
            tk.Label(
                self.grid_frame,
                text=hdr_txt,
                bg=hdr_bg,
                fg=hdr_fg,
                font=("Segoe UI", 9, "bold"),
                width=7,
                height=2,
            ).grid(row=0, column=col, padx=1, pady=1, sticky="ew")

        for row, court in enumerate(visible_courts, start=1):
            zone_short = court[3].replace("Zone ", "Z-")
            rate_txt = f"RM{RATES[court[2]]}"
            tk.Label(
                self.grid_frame,
                text=f"{court[0]} • {court[1]} ({zone_short}, {rate_txt})",
                bg="#F8FAFC",
                fg=TEXT_MAIN,
                font=("Segoe UI", 9, "bold"),
                width=24,
                height=2,
                anchor="w",
                padx=8,
            ).grid(row=row, column=0, padx=1, pady=1, sticky="ew")

            for col, hour in enumerate(HOURS, start=1):
                booking = self.store.find_booking(court[0], day, hour)
                is_past = self.is_slot_past(day, hour)

                if booking is not None:
                    cust_full = self.store.member_name(booking["member"])
                    first_name = cust_full.split(" ")[0]
                    label_text = first_name if booking["start"] == hour else "•••"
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
                    cell.bind("<Button-3>", lambda e, bid=booking["id"]: self._on_booked_right_click(e, bid))
                    cell.bind("<Button-2>", lambda e, bid=booking["id"]: self._on_booked_right_click(e, bid))

                    plan_name, _, _ = self.store.member_plan_status(booking["member"])
                    slot_range = format_slot_range(booking["start"], booking["hours"])
                    tip_title = f"Booking #{booking['id']} • {cust_full}"
                    lock_note = "\nStatus: Past (Locked)" if self.is_slot_past(booking["date"], booking["start"]) else "\nRight-click to Edit or Cancel"
                    tip_sub = (
                        f"Venue: {court[0]} - {court[1]} ({court[3]})\n"
                        f"Time: {slot_range} ({booking['hours']}h)\n"
                        f"Plan: {plan_name}  |  Paid: {money(booking['paid'])}"
                        f"{lock_note}"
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
                    cell.bind("<Button-3>", lambda e, c=court[1], h=hour: self._on_free_right_click(e, c, h))
                    cell.bind("<Button-2>", lambda e, c=court[1], h=hour: self._on_free_right_click(e, c, h))

                    tip_title = f"{court[0]} - {court[1]} ({court[3]})"
                    tip_sub = f"Slot: {hour:02d}:00 - {hour + 1:02d}:00\nRate: {money(RATES[court[2]])}/hr • Click or Right-click"
                    cell.bind("<Enter>", lambda _e, w=cell, t=tip_title, s=tip_sub, c=court[1], h=hour: self._on_free_enter(w, t, s, c, h))
                    cell.bind("<Leave>", lambda _e, c=court[1], h=hour: self._on_free_leave(c, h))

                    self.__cell_info[cell] = ["free", court[1], hour]
                    self.__cell_widgets[(court[1], hour)] = (cell, "free", None)

                cell.grid(row=row, column=col, padx=1, pady=1, sticky="ew")

        self.apply_grid_highlights()

    def _get_preview_slots(self):
        """Return a set of (court_name, hour) tuples matching current form selection on viewed date."""
        if self.form_selected_day() != self.selected_day():
            return set()
        try:
            court_name = self.court_box.get()
            start = int(self.start_box.get())
            hrs = int(self.hours_box.get())
        except (ValueError, tk.TclError):
            return set()
        return {(court_name, h) for h in range(start, start + hrs)}

    def _validate_form_state(self):
        """Validate current form fields in real time and return (is_valid, reason_text)."""
        day = self.form_selected_day()
        if day < self.store.today:
            return (False, "Past date cannot be booked")

        try:
            court_name = self.court_box.get()
            court = get_court(court_name)
            start = int(self.start_box.get())
            hrs = int(self.hours_box.get())
            if not self.customer_box.get():
                return (False, "Select a customer")
            parse_id(self.customer_box.get())
        except (ValueError, tk.TclError):
            return (False, "Incomplete booking selection")

        if self.is_slot_past(day, start):
            return (False, f"{start:02d}:00 has already passed today")

        if start + hrs > 22:
            return (False, "Exceeds 22:00 closing time")

        if self.has_slot_conflict(court[0], day, start, hrs, ignore_booking_id=self.editing_booking_id):
            return (False, "Overlaps an existing booking")

        return (True, "")

    def update_conflict_indicator(self):
        """Update live validation banner and toggle submit button state."""
        is_valid, reason = self._validate_form_state()
        if is_valid:
            self.conflict_label.config(text="✓ Slot available", foreground=SUCCESS_TEXT)
            self.submit_btn.state(["!disabled"])
        else:
            self.conflict_label.config(text=f"⚠ {reason}", foreground=DANGER_TEXT)
            self.submit_btn.state(["disabled"])

    def apply_grid_highlights(self):
        """Synchronize preview highlights, conflict warnings, and selected booking borders."""
        preview_slots = self._get_preview_slots()
        is_valid, _ = self._validate_form_state()

        for (court_name, hour), (cell, state, booking_id) in self.__cell_widgets.items():
            if not cell.winfo_exists():
                continue
            in_preview = (court_name, hour) in preview_slots

            if state == "free":
                if in_preview:
                    if is_valid:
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
                            bg="#FED7AA",
                            fg="#9A3412",
                            text="!",
                            font=("Segoe UI", 9, "bold"),
                            highlightbackground="#EA580C",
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
                elif in_preview:
                    # Visual conflict highlight: form selection collides with this booking
                    cell.config(
                        bg="#FCA5A5",
                        fg="#7F1D1D",
                        highlightbackground="#DC2626",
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

            elif state == "past":
                if in_preview:
                    cell.config(
                        bg="#FEE2E2",
                        fg=DANGER_TEXT,
                        highlightbackground="#DC2626",
                        highlightthickness=1,
                    )
                else:
                    cell.config(
                        bg=PAST_BG,
                        fg=PAST_TEXT,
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

    def start_edit_selected(self, booking_id=None):
        """Load the selected booking record into the form for editing or rescheduling."""
        if booking_id is None:
            selected = self.booking_table.selection()
            if not selected:
                return self.show_warning("Select a booking in the table (or click a red cell) first.")
            booking_id = int(selected[0])

        booking = self._find_booking_by_id(booking_id)
        if booking is None:
            return

        if self.is_slot_past(booking["date"], booking["start"]):
            return self.show_warning("Past or already-started bookings are locked and cannot be edited.")

        court_name = get_court_name(booking["court"])
        if not court_name:
            return self.show_warning(f"Court '{booking['court']}' is no longer an active venue.")

        # If the edited court is hidden by current grid filters, reveal it
        if not any(c[0] == booking["court"] for c in self.filtered_courts()):
            self.zone_filter.set("All Zones")
            self.sport_filter.set("All Sports")
            self.court_num_filter.set("All Courts")

        self.editing_booking_id = booking_id
        self.__highlighted_booking_id = booking_id

        try:
            target_date = date.fromisoformat(booking["date"])
            self.form_date_entry.set_date(target_date)
            self.date_entry.set_date(target_date)
        except (ValueError, tk.TclError):
            pass

        set_choices(self.court_box, [c[1] for c in COURTS])
        self.court_box.set(court_name)
        self.start_box.set(booking["start"])
        self.hours_box.set(booking["hours"])

        cust_label = f"{booking['member']} - {self.store.member_name(booking['member'])}"
        if cust_label in list(self.customer_box["values"]):
            self.customer_box.set(cust_label)

        self.draw_grid()
        self._on_form_changed()
        self.selected_label.config(
            text=f"Editing Booking #{booking_id}: adjust Date, Court, Start Hour, Hours, or Customer and click Save #{booking_id}."
        )

    def exit_edit_mode(self):
        """Cancel active booking edit mode and restore default Create mode."""
        self.editing_booking_id = None
        try:
            self.form_date_entry.set_date(self.date_entry.get_date())
        except (ValueError, tk.TclError):
            pass
        self._on_form_changed()
        self.selected_label.config(
            text="Edit cancelled. Click green cells to preview & book, or right-click cells for quick actions."
        )

    def save_booking(self):
        """Validate inputs and either create a new booking or update/reschedule an existing one."""
        is_valid, reason = self._validate_form_state()
        if not is_valid:
            return self.show_warning(reason)

        day = self.form_selected_day()
        try:
            court = get_court(self.court_box.get())
            start = int(self.start_box.get())
            hrs = int(self.hours_box.get())
            member_id = parse_id(self.customer_box.get())
        except (ValueError, tk.TclError):
            return self.show_warning("Please select valid date, court, hour, duration, and customer values.")

        price = self.calculate_price()
        slot_range = format_slot_range(start, hrs)

        if self.editing_booking_id is not None:
            bid = self.editing_booking_id
            self.store.update_booking(bid, court[0], day, start, hrs, member_id, price)
            self.editing_booking_id = None
            self.__highlighted_booking_id = bid
            self.show_info("Booking Updated", f"Booking #{bid} updated to {court[1]} on {day} ({slot_range}).\nNew Total: {money(price)}")
        else:
            bid = self.store.create_booking(court[0], day, start, hrs, member_id, price)
            self.__highlighted_booking_id = bid
            self.show_info("Booked", f"Booking #{bid}: {court[1]} booked on {day} ({slot_range}).\nPaid: {money(price)}")

        # Keep top calendar aligned with the saved/rescheduled booking date
        try:
            self.date_entry.set_date(date.fromisoformat(day))
        except (ValueError, tk.TclError):
            pass

        self.on_refresh()

    def cancel_booking(self, booking_id=None):
        """Delete a future booking record and refund its paid amount."""
        if booking_id is None:
            selected = self.booking_table.selection()
            if not selected:
                return self.show_warning("Select a booking in the table first.")
            booking_id = int(selected[0])

        booking = self._find_booking_by_id(booking_id)
        if booking is None:
            return

        if self.is_slot_past(booking["date"], booking["start"]):
            return self.show_warning("Past or already-started bookings cannot be cancelled or refunded.")

        if messagebox.askyesno("Cancel booking", f"Cancel booking #{booking_id} and refund {money(booking['paid'])}?"):
            self.__highlighted_booking_id = None
            if self.editing_booking_id == booking_id:
                self.editing_booking_id = None
            self.store.cancel_booking(booking_id)
            self.on_refresh()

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
            court_name = court_rec[1] if court_rec is not None else booking["court"]
            zone_name = court_rec[3] if court_rec is not None else "-"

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
        """Refresh KPIs, visual calendar grid, form choices, validation, and daily bookings table."""
        self.update_kpis()
        self.draw_grid()
        if self.editing_booking_id is None:
            self.selected_label.config(
                text="Tip: Click green cells to preview & book, or right-click any cell for quick actions (Esc cancels edit)."
            )
        set_choices(self.court_box, [court[1] for court in COURTS])
        set_choices(self.customer_box, self.store.member_choices())
        self.update_price()
        self.update_conflict_indicator()
        self.apply_grid_highlights()
        self.refresh_table()