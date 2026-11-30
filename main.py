import tkinter as tk
from tkinter import ttk, messagebox
import json
import calendar
from datetime import date, timedelta

# ================================================================
#  main.py  —  入口文件：共用设置 + 工具函数 + 数据类 + 主程序
#  各功能模块（court_booking.py 等）单独放在别的文件，在 ApexApp 里注册即可
# ================================================================

# ---------------------------------------------------------------- Shared Settings

DATA_FILE = "sports_centre_data.json"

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
        tk.Label(header, text="SPORTS CENTRE MANAGEMENT SYSTEM", bg=HEADER_BG, fg="white", font=FONT_TITLE).pack(side="left", pady=12)
        tk.Label(header, text="  |   AMCS1034 Practical Assignment", bg=HEADER_BG, fg="#94A3B8",
         font=FONT_BODY).pack(side="left", pady=14)

        # Sidebar Notebook
        self.notebook = ttk.Notebook(self.root, style="Left.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        # Register Tabs
        # 注意：模块文件要在这里（函数里面）才 import，不能写在 main.py 最上面，
        # 否则 main.py 和模块文件会互相等对方，造成循环导入报错。
        from court_booking import BookingTab
        # from coaching import CoachingTab
        # from finance import FinanceTab
        # from membership import MembershipTab
        # from ranking import RankingTab

        # 列表的顺序 = 左边标签的顺序。每做好一个模块，就加一行。
        self.tabs = [
            BookingTab(self.notebook, self.store, self.refresh_all),
            # CoachingTab(self.notebook, self.store, self.refresh_all),
            # FinanceTab(self.notebook, self.store, self.refresh_all),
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