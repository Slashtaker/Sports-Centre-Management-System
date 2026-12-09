# Facility & Court Booking Module: provide visual calendar grid showing court/field
# availability per hour, broken down by zone, court number, or sport type.
# LEE WEI CHERN
import tkinter as tk
from datetime import date
from tkinter import ttk

from tkcalendar import DateEntry

# Shared UI helpers and settings
from Utils import (
    BORDER_GREY,
    CARD_WHITE,
    FONT_BOLD,
    FONT_TITLE,
    SKY_PRIMARY,
    TEXT_MAIN,
    Tab,
    make_table,
    money,
    parse_id,
    set_choices,
)

# preset court hours and rates
HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
RATES = {"Badminton": 20, "Tennis": 80}

# [Court ID, Court Name, Sport Type, Zone]
COURTS = [
    ["B1", "Badminton 1", "Badminton", "Zone A"],
    ["B2", "Badminton 2", "Badminton", "Zone A"],
    ["B3", "Badminton 3", "Badminton", "Zone A"],
    ["T1", "Tennis A", "Tennis", "Zone B"],
    ["T2", "Tennis B", "Tennis", "Zone B"],
]


def get_court(name):
    for court in COURTS:
        if court[1] == name:
            return court
    return COURTS[0]


def get_court_name(court_id):
    for court in COURTS:
        if court[0] == court_id:
            return court[1]
    return ""


class BookingDateEntry(DateEntry):
    def _on_focus_out_cal(self, event):
        focused_widget = self.focus_get()
        if (
            focused_widget is not None
            and focused_widget.winfo_toplevel() == self._top_cal
        ):
            self._calendar.focus_force()
            return
        super()._on_focus_out_cal(event)


# BookingTab UI
class BookingTab(Tab):
    """Inherits the shared tab frame and helpers from Tab; overrides refresh()."""

    def __init__(self, notebook, store, on_refresh):
        super().__init__(notebook, store, on_refresh, title="  Court Booking")
        self.__cell_info = {}
        self.book_date = tk.StringVar(value=store.today)
        self.sport_filter = tk.StringVar(value="All")
        self.build_ui()

    def build_ui(self):
        ttk.Label(self.frame, text="Court Booking & Schedule", font=FONT_TITLE).pack(
            anchor="w", pady=(0, 10)
        )

        # calendar & sport filter bar
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Date:", font=FONT_BOLD).pack(side="left")
        self.date_entry = BookingDateEntry(
            top,
            textvariable=self.book_date,
            width=13,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.date_entry.set_date(date.fromisoformat(self.store.today))
        self.date_entry.pack(side="left", padx=6)
        self.date_entry.bind("<<DateEntrySelected>>", lambda _e: self.refresh())

        ttk.Label(top, text="   Sport:", font=FONT_BOLD).pack(side="left")
        filter_box = ttk.Combobox(
            top,
            textvariable=self.sport_filter,
            values=["All", "Badminton", "Tennis"],
            state="readonly",
            width=12,
        )
        filter_box.pack(side="left", padx=6)
        filter_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(
            top,
            text="     Green = Available (click to book)     Red = Booked (click to select)",
            style="Muted.TLabel",
        ).pack(side="left")

        # court availability grid
        grid_box = tk.Frame(
            self.frame,
            bg=CARD_WHITE,
            padx=8,
            pady=8,
            highlightbackground=BORDER_GREY,
            highlightthickness=1,
        )
        grid_box.pack(anchor="w", pady=8)
        self.grid_frame = tk.Frame(grid_box, bg=CARD_WHITE)
        self.grid_frame.pack()

        self.selected_label = ttk.Label(self.frame, text="", style="Muted.TLabel")
        self.selected_label.pack(anchor="w", pady=(0, 6))

        # new booking form
        form = ttk.LabelFrame(self.frame, text="New Booking", padding=12)
        form.pack(fill="x", pady=4)

        self.court_box = self.add_dropdown(
            form, "Court", [court[1] for court in COURTS], 0, 15, 0
        )
        self.start_box = self.add_dropdown(form, "Start Hour", HOURS, 1, 7, 10)
        self.hours_box = self.add_dropdown(form, "Hours", [1, 2, 3, 4], 2, 7, 0)
        self.customer_box = self.add_dropdown(form, "Customer", [], 3, 24, None)

        self.price_label = ttk.Label(
            form,
            text="",
            style="Card.TLabel",
            font=("Segoe UI", 12, "bold"),
            foreground=SKY_PRIMARY,
        )
        self.price_label.grid(row=1, column=4, padx=14)
        ttk.Button(
            form, text="Book Now", style="Primary.TButton", command=self.book_now
        ).grid(row=1, column=5, padx=6)

        # summary and cancel booking
        list_header = ttk.Frame(self.frame)
        list_header.pack(fill="x", pady=(12, 4))
        ttk.Label(list_header, text="Bookings on Selected Date", font=FONT_BOLD).pack(
            side="left"
        )
        ttk.Button(
            list_header,
            text="Cancel Selected Booking",
            style="Danger.TButton",
            command=self.cancel_booking,
        ).pack(side="right")
        self.booking_table = make_table(
            self.frame,
            ("ID", "Court", "Time", "Customer", "Paid"),
            4,
            [80, 160, 160, 240, 140],
        )

    def add_dropdown(self, parent, label, values, col, width, default_idx):
        ttk.Label(parent, text=label, style="Card.TLabel").grid(
            row=0, column=col, sticky="w", padx=6
        )
        box = ttk.Combobox(parent, values=values, state="readonly", width=width)
        box.grid(row=1, column=col, padx=6, pady=(2, 0))
        if default_idx is not None:
            box.current(default_idx)
        box.bind("<<ComboboxSelected>>", self.update_price)
        return box

    def filtered_courts(self):
        selected_sport = self.sport_filter.get()
        if selected_sport == "All":
            return COURTS
        return [court for court in COURTS if court[2] == selected_sport]

    def cell_clicked(self, event):
        info = self.__cell_info[event.widget]
        if info[0] == "free":
            self.court_box.set(info[1])
            self.start_box.set(info[2])
            self.update_price()
            self.selected_label.config(
                text=f"Selected: {info[1]} at {info[2]}:00. Choose hours and customer, then press Book Now."
            )
        else:
            self.booking_table.selection_set(str(info[1]))
            self.selected_label.config(
                text=f"Booking #{info[1]} selected below. Press Cancel to remove it."
            )

    def draw_grid(self):
        """Render the hourly court availability calendar grid."""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.__cell_info.clear()
        day = self.book_date.get()

        tk.Label(
            self.grid_frame,
            text="Court",
            bg="#E2E8F0",
            fg="#334155",
            font=("Segoe UI", 9, "bold"),
            width=18,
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
            tk.Label(
                self.grid_frame,
                text=f"{court[1]}",
                bg="#F8FAFC",
                fg=TEXT_MAIN,
                font=("Segoe UI", 9, "bold"),
                width=18,
                height=2,
                anchor="w",
                padx=6,
            ).grid(row=row, column=0, padx=1, pady=1)

            for col, hour in enumerate(HOURS, start=1):
                booking = self.store.find_booking(court[0], day, hour)
                if booking is None:
                    cell = tk.Label(
                        self.grid_frame,
                        text="",
                        bg="#DCFCE7",
                        fg="#166534",
                        font=("Segoe UI", 9),
                        width=7,
                        height=2,
                    )
                    if day >= self.store.today:
                        cell.config(cursor="hand2")
                        cell.bind("<Button-1>", self.cell_clicked)
                        cell.bind("<Enter>", lambda _e, w=cell: w.config(bg="#86EFAC"))
                        cell.bind("<Leave>", lambda _e, w=cell: w.config(bg="#DCFCE7"))
                        self.__cell_info[cell] = ["free", court[1], hour]
                else:
                    label_text = (
                        self.store.member_name(booking["member"]).split(" ")[0]
                        if booking["start"] == hour
                        else ""
                    )
                    cell = tk.Label(
                        self.grid_frame,
                        text=label_text,
                        bg="#FEE2E2",
                        fg="#991B1B",
                        font=("Segoe UI", 9, "bold"),
                        width=7,
                        height=2,
                        cursor="hand2",
                    )
                    cell.bind("<Button-1>", self.cell_clicked)
                    cell.bind("<Enter>", lambda _e, w=cell: w.config(bg="#FCA5A5"))
                    cell.bind("<Leave>", lambda _e, w=cell: w.config(bg="#FEE2E2"))
                    self.__cell_info[cell] = ["booked", booking["id"]]
                cell.grid(row=row, column=col, padx=1, pady=1)

    def calculate_price(self):
        court = get_court(self.court_box.get())
        hrs = int(self.hours_box.get())
        discount = self.store.member_discount(parse_id(self.customer_box.get()))
        return RATES[court[2]] * hrs * (1 - discount)

    def update_price(self, _event=None):
        if self.customer_box.get():
            self.price_label.config(text="Total: " + money(self.calculate_price()))

    def book_now(self):
        day = self.book_date.get()
        if day < self.store.today:
            return self.show_warning("You cannot book a date in the past.")

        court = get_court(self.court_box.get())
        start = int(self.start_box.get())
        hrs = int(self.hours_box.get())

        if start + hrs > 22:
            return self.show_warning("Bookings must end by 22:00.")

        for hour in range(start, start + hrs):
            if self.store.find_booking(court[0], day, hour) is not None:
                return self.show_warning("That time overlaps an existing booking.")

        price = self.calculate_price()
        member_id = parse_id(self.customer_box.get())
        self.store.create_booking(court[0], day, start, hrs, member_id, price)

        self.show_info("Booked", f"{court[1]} booked on {day}.\nPaid: {money(price)}")
        self.on_refresh()

    def cancel_booking(self):
        selected = self.booking_table.selection()
        if not selected:
            return self.show_warning("Select a booking in the table first.")

        booking_id = int(selected[0])
        for booking in self.store.data["bookings"]:
            if booking["id"] == booking_id:
                if self.ask_yes_no(
                    "Cancel booking",
                    f"Cancel booking {booking_id} and refund {money(booking['paid'])}?",
                ):
                    self.store.cancel_booking(booking_id)
                    self.on_refresh()
                return

    # Override Tab.refresh(): redraw the grid and table when data changes.
    def refresh(self):
        self.draw_grid()
        self.selected_label.config(
            text="Click a green cell to choose a time, or a red cell to select that booking."
        )
        set_choices(self.court_box, [court[1] for court in self.filtered_courts()])
        set_choices(self.customer_box, self.store.member_choices())
        self.update_price()

        self.clear_table(self.booking_table)

        day = self.book_date.get()
        for idx, booking in enumerate(self.store.data["bookings"]):
            if booking["date"] == day:
                tag = "even" if idx % 2 == 0 else "odd"
                values = (
                    booking["id"],
                    get_court_name(booking["court"]),
                    f"{booking['start']}:00 - {booking['start'] + booking['hours']}:00",
                    self.store.member_name(booking["member"]),
                    money(booking["paid"]),
                )
                self.booking_table.insert(
                    "", "end", iid=str(booking["id"]), values=values, tags=(tag,)
                )
