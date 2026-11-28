# Facility & Court Booking Module: provide visual calendar grid showing court/field
# availability per hour, broken down by zone, court number, or sport type.
# LEE WEI CHERN
import tkinter as tk
from tkinter import ttk, messagebox
import json
import calendar
from datetime import date, timedelta

DATA_FILE = "sports_centre_data.json"
HOURS = [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
RATES = {"Badminton": 20, "Futsal": 80}

COURTS = [
    ["B1", "Badminton 1", "Badminton"],
    ["B2", "Badminton 2", "Badminton"],
    ["B3", "Badminton 3", "Badminton"],
    ["F1", "Futsal A", "Futsal"],
    ["F2", "Futsal B", "Futsal"],
]

PLANS = {
    "Annual": [600, 0.20, 365],
    "Monthly": [60, 0.10, 30],
    "Pay-As-You-Go": [0, 0, 0],
    "VIP": [1200, 0.25, 365],
    "Youth": [40, 0.15, 30],
    "Senior": [40, 0.15, 30],
    "Family": [150, 0.15, 365],
}

# Colors & Fonts
HEADER_BG = "#0F172A"
SKY_BLUE = "#7DD3FC"
SKY_HOVER = "#38BDF8"
SKY_PRIMARY = "#0284C7"
BG_MAIN = "#F1F5F9"
CARD_WHITE = "#FFFFFF"
BORDER_GREY = "#CBD5E1"
TEXT_MAIN = "#1E293B"
TEXT_MUTED = "#64748B"

FONT_BODY = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 14, "bold")


# ---------------------------------------------------------------- Simple Helpers

def money(amount):
    return f"RM {amount:.2f}"


def warn(message):
    messagebox.showwarning("Check your input", message)


def parse_id(text):
    return int(text.split(" - ")[0])


def get_court(name):
    for c in COURTS:
        if c[1] == name:
            return c
    return COURTS[0]


def get_court_name(court_id):
    for c in COURTS:
        if c[0] == court_id:
            return c[1]
    return ""


def set_choices(box, choices):
    box["values"] = choices
    if box.get() not in choices and choices:
        box.set(choices[0])


def make_table(parent, columns, height, widths):
    wrapper = ttk.Frame(parent)
    wrapper.pack(fill="x")

    table = ttk.Treeview(wrapper, columns=columns, show="headings", height=height)
    scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)

    table.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    table.tag_configure("even", background="#F8FAFC")
    table.tag_configure("odd", background="#FFFFFF")

    for col, w in zip(columns, widths):
        table.heading(col, text=col)
        table.column(col, width=w, minwidth=w, stretch=False)

    return table


def open_calendar(root, target_var, today_str, on_select):
    top = tk.Toplevel(root)
    top.title("Select Date")
    top.configure(bg=CARD_WHITE)
    top.resizable(False, False)
    top.grab_set()

    cur = date.fromisoformat(target_var.get())
    state = {"y": cur.year, "m": cur.month}

    header = tk.Frame(top, bg="#0EA5E9", padx=8, pady=8)
    header.pack(fill="x")
    month_lbl = tk.Label(header, text="", bg="#0EA5E9", fg="white", font=("Segoe UI", 11, "bold"), width=12)
    cal_frame = tk.Frame(top, bg=CARD_WHITE, padx=10, pady=10)
    cal_frame.pack()

    def pick_day(d_str):
        target_var.set(d_str)
        top.destroy()
        on_select()

    def render():
        for w in cal_frame.winfo_children():
            w.destroy()
        month_lbl.config(text=f"{state['y']}-{state['m']:02d}")

        for col, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            tk.Label(cal_frame, text=name, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold"), width=4).grid(row=0, column=col, pady=(0, 4))

        for r, week in enumerate(calendar.monthcalendar(state["y"], state["m"]), start=1):
            for c, day in enumerate(week):
                if day == 0:
                    continue
                d_str = f"{state['y']}-{state['m']:02d}-{day:02d}"
                selected = d_str == target_var.get()
                bg = "#0EA5E9" if selected else ("#E0F2FE" if d_str == today_str else "#F8FAFC")
                fg = "white" if selected else TEXT_MAIN

                tk.Button(
                    cal_frame, text=str(day), width=3, relief="flat", bg=bg, fg=fg,
                    cursor="hand2", command=lambda d=d_str: pick_day(d)
                ).grid(row=r, column=c, padx=2, pady=2)

    def shift(delta):
        m = state["m"] + delta
        if m == 0:
            state["y"], state["m"] = state["y"] - 1, 12
        elif m == 13:
            state["y"], state["m"] = state["y"] + 1, 1
        else:
            state["m"] = m
        render()

    tk.Button(header, text="<", width=3, relief="flat", bg=SKY_PRIMARY, fg="white", command=lambda: shift(-1)).pack(side="left")
    month_lbl.pack(side="left", expand=True)
    tk.Button(header, text=">", width=3, relief="flat", bg=SKY_PRIMARY, fg="white", command=lambda: shift(1)).pack(side="right")
    render()


# ---------------------------------------------------------------- 1. Data Manager Class

class SportsCentreStore:
    def __init__(self, filepath):
        self.filepath = filepath
        self.today = str(date.today())
        self.data = self.load()

    def days_from_now(self, n):
        return str(date.today() + timedelta(days=n))

    def make_demo_data(self):
        return {
            "next_id": 10,
            "members": [
                {"id": 1, "name": "Aiman Hakim", "phone": "012-3456789", "dob": "2001-03-12", "plan": "Monthly", "expires": self.days_from_now(20)},
                {"id": 2, "name": "Mei Ling Tan", "phone": "013-2223344", "dob": "1995-07-30", "plan": "VIP", "expires": self.days_from_now(200)},
                {"id": 3, "name": "Ravi Kumar", "phone": "016-7788990", "dob": "1988-01-05", "plan": "Annual", "expires": self.days_from_now(90)},
                {"id": 4, "name": "Siti Aminah", "phone": "011-5566778", "dob": "2008-09-14", "plan": "Pay-As-You-Go", "expires": "-"},
            ],
            "bookings": [
                {"id": 1, "court": "B1", "date": self.today, "start": 18, "hours": 2, "member": 1, "paid": 36.0},
                {"id": 2, "court": "F1", "date": self.today, "start": 20, "hours": 1, "member": 0, "paid": 80.0},
            ],
            "payments": [
                {"date": self.today, "category": "Court Rental", "amount": 36.0, "reference": "Booking #1"},
                {"date": self.today, "category": "Court Rental", "amount": 80.0, "reference": "Booking #2"},
            ],
        }

    def load(self):
        try:
            with open(self.filepath, "r") as f:
                return json.load(f)
        except (OSError, ValueError):
            return self.make_demo_data()

    def save(self):
        with open(self.filepath, "w") as f:
            json.dump(self.data, f, indent=1)

    def new_id(self):
        self.data["next_id"] += 1
        return self.data["next_id"]

    def add_payment(self, category, amount, reference):
        self.data["payments"].append({"date": self.today, "category": category, "amount": amount, "reference": reference})

    def member_name(self, member_id):
        if member_id == 0:
            return "Walk-in guest"
        for m in self.data["members"]:
            if m["id"] == member_id:
                return m["name"]
        return "Unknown"

    def member_discount(self, member_id):
        for m in self.data["members"]:
            if m["id"] == member_id:
                if m["expires"] == "-" or m["expires"] >= self.today:
                    return PLANS[m["plan"]][1]
        return 0

    def member_choices(self):
        choices = ["0 - Walk-in guest"]
        for m in self.data["members"]:
            choices.append(f"{m['id']} - {m['name']}")
        return choices

    def find_booking(self, court_id, day, hour):
        for b in self.data["bookings"]:
            if b["court"] == court_id and b["date"] == day and b["start"] <= hour < b["start"] + b["hours"]:
                return b
        return None

    def create_booking(self, court_id, day, start, hrs, member_id, price):
        booking_id = self.new_id()
        self.data["bookings"].append({
            "id": booking_id, "court": court_id, "date": day,
            "start": start, "hours": hrs, "member": member_id, "paid": price
        })
        self.add_payment("Court Rental", price, f"Booking #{booking_id}")

    def cancel_booking(self, booking_id):
        for b in self.data["bookings"]:
            if b["id"] == booking_id:
                self.data["bookings"].remove(b)
                self.add_payment("Court Rental", -b["paid"], f"Refund #{booking_id}")
                return


# ---------------------------------------------------------------- 2. Court Booking Tab Class

class BookingTab:
    def __init__(self, notebook, store, on_refresh):
        self.store = store
        self.on_refresh = on_refresh
        self.cell_info = {}
        self.book_date = tk.StringVar(value=store.today)

        self.frame = ttk.Frame(notebook, padding=18)
        notebook.add(self.frame, text="  Court Booking")
        self.build_ui()

    def build_ui(self):
        ttk.Label(self.frame, text="Court Booking & Schedule", font=FONT_TITLE).pack(anchor="w", pady=(0, 10))

        # Date Picker Bar
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Date:", font=FONT_BOLD).pack(side="left")
        ttk.Entry(top, textvariable=self.book_date, width=13, state="readonly").pack(side="left", padx=6)
        ttk.Button(
            top, text="Select Date", style="Primary.TButton",
            command=lambda: open_calendar(self.frame.winfo_toplevel(), self.book_date, self.store.today, self.refresh)
        ).pack(side="left")
        ttk.Label(top, text="     Green = Available (click to book)     Red = Booked (click to select)", style="Muted.TLabel").pack(side="left")

        # Availability Grid
        grid_box = tk.Frame(self.frame, bg=CARD_WHITE, padx=8, pady=8, highlightbackground=BORDER_GREY, highlightthickness=1)
        grid_box.pack(anchor="w", pady=8)
        self.grid_frame = tk.Frame(grid_box, bg=CARD_WHITE)
        self.grid_frame.pack()

        self.selected_label = ttk.Label(self.frame, text="", style="Muted.TLabel")
        self.selected_label.pack(anchor="w", pady=(0, 6))

        # Booking Form
        form = ttk.LabelFrame(self.frame, text="New Booking", padding=12)
        form.pack(fill="x", pady=4)

        self.court_box = self.add_dropdown(form, "Court", [c[1] for c in COURTS], 0, 15, 0)
        self.start_box = self.add_dropdown(form, "Start Hour", HOURS, 1, 7, 10)
        self.hours_box = self.add_dropdown(form, "Hours", [1, 2, 3, 4], 2, 7, 0)
        self.customer_box = self.add_dropdown(form, "Customer", [], 3, 24, None)

        self.price_label = ttk.Label(form, text="", style="Card.TLabel", font=("Segoe UI", 12, "bold"), foreground=SKY_PRIMARY)
        self.price_label.grid(row=1, column=4, padx=14)
        ttk.Button(form, text="Book Now", style="Primary.TButton", command=self.book_now).grid(row=1, column=5, padx=6)

        # Bookings Table
        ttk.Label(self.frame, text="Bookings on Selected Date", font=FONT_BOLD).pack(anchor="w", pady=(12, 4))
        self.booking_table = make_table(self.frame, ("ID", "Court", "Time", "Customer", "Paid"), 5, [80, 160, 160, 240, 140])
        ttk.Button(self.frame, text="Cancel Selected Booking", style="Danger.TButton", command=self.cancel_booking).pack(anchor="w", pady=8)

    def add_dropdown(self, parent, label, values, col, width, default_idx):
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=0, column=col, sticky="w", padx=6)
        box = ttk.Combobox(parent, values=values, state="readonly", width=width)
        box.grid(row=1, column=col, padx=6, pady=(2, 0))
        if default_idx is not None:
            box.current(default_idx)
        box.bind("<<ComboboxSelected>>", self.update_price)
        return box

    def cell_clicked(self, event):
        info = self.cell_info[event.widget]
        if info[0] == "free":
            self.court_box.set(info[1])
            self.start_box.set(info[2])
            self.update_price()
            self.selected_label.config(text=f"Selected: {info[1]} at {info[2]}:00. Choose hours and customer, then press Book Now.")
        else:
            self.booking_table.selection_set(str(info[1]))
            self.selected_label.config(text=f"Booking #{info[1]} selected below. Press Cancel to remove it.")

    def draw_grid(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.cell_info.clear()
        day = self.book_date.get()

        tk.Label(self.grid_frame, text="Court / Time", bg="#E2E8F0", fg="#334155", font=("Segoe UI", 9, "bold"), width=14, height=2).grid(row=0, column=0, padx=1, pady=1)
        for col, h in enumerate(HOURS, start=1):
            tk.Label(self.grid_frame, text=f"{h:02d}:00", bg="#E2E8F0", fg="#334155", font=("Segoe UI", 9, "bold"), width=7, height=2).grid(row=0, column=col, padx=1, pady=1)

        for row, c in enumerate(COURTS, start=1):
            tk.Label(self.grid_frame, text=c[1], bg="#F8FAFC", fg=TEXT_MAIN, font=("Segoe UI", 9, "bold"), width=14, height=2, anchor="w", padx=8).grid(row=row, column=0, padx=1, pady=1)
            for col, h in enumerate(HOURS, start=1):
                b = self.store.find_booking(c[0], day, h)
                if b is None:
                    cell = tk.Label(self.grid_frame, text="", bg="#DCFCE7", fg="#166534", font=("Segoe UI", 9), width=7, height=2)
                    if day >= self.store.today:
                        cell.config(cursor="hand2")
                        cell.bind("<Button-1>", self.cell_clicked)
                        cell.bind("<Enter>", lambda e, w=cell: w.config(bg="#86EFAC"))
                        cell.bind("<Leave>", lambda e, w=cell: w.config(bg="#DCFCE7"))
                        self.cell_info[cell] = ["free", c[1], h]
                else:
                    text = self.store.member_name(b["member"]).split(" ")[0] if b["start"] == h else ""
                    cell = tk.Label(self.grid_frame, text=text, bg="#FEE2E2", fg="#991B1B", font=("Segoe UI", 9, "bold"), width=7, height=2, cursor="hand2")
                    cell.bind("<Button-1>", self.cell_clicked)
                    cell.bind("<Enter>", lambda e, w=cell: w.config(bg="#FCA5A5"))
                    cell.bind("<Leave>", lambda e, w=cell: w.config(bg="#FEE2E2"))
                    self.cell_info[cell] = ["booked", b["id"]]
                cell.grid(row=row, column=col, padx=1, pady=1)

    def calculate_price(self):
        court = get_court(self.court_box.get())
        hrs = int(self.hours_box.get())
        discount = self.store.member_discount(parse_id(self.customer_box.get()))
        return RATES[court[2]] * hrs * (1 - discount)

    def update_price(self, event=None):
        if self.customer_box.get():
            self.price_label.config(text="Total: " + money(self.calculate_price()))

    def book_now(self):
        day = self.book_date.get()
        if day < self.store.today:
            return warn("You cannot book a date in the past.")

        court = get_court(self.court_box.get())
        start = int(self.start_box.get())
        hrs = int(self.hours_box.get())

        if start + hrs > 22:
            return warn("Bookings must end by 22:00.")

        for h in range(start, start + hrs):
            if self.store.find_booking(court[0], day, h) is not None:
                return warn("That time overlaps an existing booking.")

        price = self.calculate_price()
        member_id = parse_id(self.customer_box.get())
        self.store.create_booking(court[0], day, start, hrs, member_id, price)

        messagebox.showinfo("Booked", f"{court[1]} booked on {day}.\nPaid: {money(price)}")
        self.on_refresh()

    def cancel_booking(self):
        selected = self.booking_table.selection()
        if not selected:
            return warn("Select a booking in the table first.")

        booking_id = int(selected[0])
        for b in self.store.data["bookings"]:
            if b["id"] == booking_id:
                if messagebox.askyesno("Cancel booking", f"Cancel booking #{booking_id} and refund {money(b['paid'])}?"):
                    self.store.cancel_booking(booking_id)
                    self.on_refresh()
                return

    def refresh(self):
        self.draw_grid()
        self.selected_label.config(text="Click a green cell to choose a time, or a red cell to select that booking.")
        set_choices(self.customer_box, self.store.member_choices())
        self.update_price()

        for row in self.booking_table.get_children():
            self.booking_table.delete(row)

        day = self.book_date.get()
        for idx, b in enumerate(self.store.data["bookings"]):
            if b["date"] == day:
                tag = "even" if idx % 2 == 0 else "odd"
                values = (b["id"], get_court_name(b["court"]), f"{b['start']}:00 - {b['start'] + b['hours']}:00",
                          self.store.member_name(b["member"]), money(b["paid"]))
                self.booking_table.insert("", "end", iid=str(b["id"]), values=values, tags=(tag,))


# ---------------------------------------------------------------- 3. Main App Controller

class ApexApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sports Centre Management System")
        self.root.geometry("1280x800")
        self.root.minsize(1200, 720)
        self.root.configure(bg=BG_MAIN)

        self.store = SportsCentreStore(DATA_FILE)
        self.setup_styles()

        # Top Banner
        header = tk.Frame(self.root, bg=HEADER_BG, height=54, padx=20)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="SPORTS CENTRE MANAGEMENT SYSTEM", bg=HEADER_BG, fg="white", font=("Segoe UI", 13, "bold")).pack(side="left", pady=12)

        # Sidebar Notebook
        self.notebook = ttk.Notebook(self.root, style="Left.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        # Register Tabs
        self.tabs = [
            BookingTab(self.notebook, self.store, self.refresh_all)
        ]
        self.refresh_all()

    def setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TFrame", background=BG_MAIN)
        style.configure("TLabel", background=BG_MAIN, foreground=TEXT_MAIN, font=FONT_BODY)
        style.configure("Card.TLabel", background=CARD_WHITE, foreground=TEXT_MAIN, font=FONT_BODY)
        style.configure("Muted.TLabel", background=BG_MAIN, foreground=TEXT_MUTED, font=("Segoe UI", 9))

        style.configure("TLabelframe", background=CARD_WHITE, bordercolor=BORDER_GREY, relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=BG_MAIN, foreground=TEXT_MAIN, font=FONT_BOLD)

        style.configure("Primary.TButton", background=SKY_PRIMARY, foreground="white", font=FONT_BOLD, padding=[16, 7], borderwidth=0)
        style.map("Primary.TButton", background=[("active", "#0369A1")])

        style.configure("Danger.TButton", background="#FEE2E2", foreground="#B91C1C", font=FONT_BOLD, padding=[14, 6], borderwidth=0)
        style.map("Danger.TButton", background=[("active", "#FECACA")])

        style.configure("Treeview", background=CARD_WHITE, fieldbackground=CARD_WHITE, foreground=TEXT_MAIN, font=FONT_BODY, rowheight=30)
        style.configure("Treeview.Heading", background="#E2E8F0", foreground=TEXT_MAIN, font=("Segoe UI", 9, "bold"), padding=[8, 6])
        style.map("Treeview", background=[("selected", "#BAE6FD")], foreground=[("selected", HEADER_BG)])

        style.configure("Left.TNotebook", tabposition="wn", background=SKY_BLUE, borderwidth=0)
        style.configure("Left.TNotebook.Tab", width=20, padding=[18, 15], anchor="w", background=SKY_BLUE, foreground=HEADER_BG, font=("Segoe UI", 11, "bold"))
        style.map("Left.TNotebook.Tab", background=[("selected", BG_MAIN), ("active", SKY_HOVER)], foreground=[("selected", SKY_PRIMARY), ("active", "white")])

        style.map("Left.TNotebook.Tab",
                  background=[("selected", BG_MAIN), ("active", SKY_HOVER)],
                  foreground=[("selected", SKY_PRIMARY), ("active", "white")],
                  padding=[("selected", [18, 15]), ("active", [18, 15])],
                  expand=[("selected", [0, 0, 0, 0])])

    def refresh_all(self):
        self.store.save()
        for tab in self.tabs:
            tab.refresh()


if __name__ == "__main__":
    root = tk.Tk()
    app = ApexApp(root)
    root.mainloop()
