
import json
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk
from typing import Any

from Utils import (
    BG_MAIN,
    BORDER_GREY,
    CARD_WHITE,
    DATA_FILE,
    FONT_BODY,
    FONT_BOLD,
    FONT_TITLE,
    HEADER_BG,
    PLANS,
    SKY_BLUE,
    SKY_HOVER,
    SKY_PRIMARY,
    SPORTS,
    TEXT_MAIN,
    TEXT_MUTED,
)

# ---------------------------------------------------------------- 1. Data Manager Class

class SportsCentreStore:

    def __init__(self, filepath):
        self.filepath = filepath
        self.today = str(date.today())
        self.__data: dict[str, Any] | None = None

    def days_from_now(self, n):
        return str(date.today() + timedelta(days=n))

    def make_demo_data(self) -> dict[str, Any]:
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
            "products": [
                {"id": 1, "name": "Mineral Water", "price": 2.0, "stock": 50},
                {"id": 2, "name": "Isotonic Drink", "price": 4.0, "stock": 40},
            ],
            "players": [],
            "matches": [],
            "rankings": {sport: [] for sport in SPORTS},
            "base_rankings": {sport: [] for sport in SPORTS},
        }

    @property
    def data(self) -> dict[str, Any]:
        # Load only on the first access, then cache it
        if self.__data is None:
            self.__data = self.load()
        return self.__data

    @data.setter
    def data(self, new_data: dict[str, Any]) -> None:
        if not isinstance(new_data, dict):
            raise TypeError("Data must be a dictionary.")
        self.__data = new_data
        self.save()

    def load(self, filepath: str | None = None) -> dict[str, Any]:
        # if a filepath is provided, use it; otherwise, use the default filepath
        # 兼容别的文件读和写
        if filepath is not None:
            try:
                with open(filepath, "r", encoding="utf-8") as file:
                    loaded = json.load(file)
                    return loaded if isinstance(loaded, dict) else self.make_demo_data()
            except (OSError, ValueError):
                return self.make_demo_data()
        else:
            try:
                with open(self.filepath, "r", encoding="utf-8") as file:
                    loaded = json.load(file)
                    return loaded if isinstance(loaded, dict) else self.make_demo_data()
            except (OSError, ValueError):
                return self.make_demo_data()

    def save(self, filepath: str | None = None, data: dict[str, Any] | None = None) -> None:
        # if no filepath is provided, use the default filepath
        # 兼容别的文件读和写
        if filepath is not None and data is not None:
            with open(filepath, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=1, ensure_ascii=False)
        else:
            with open(self.filepath, "w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=1, ensure_ascii=False)

    def new_id(self) -> int:
        next_id = self.data["next_id"]
        if not isinstance(next_id, int):
            raise TypeError("next_id must be an integer.")
        next_id += 1
        self.data["next_id"] = next_id
        return next_id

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

    def find_player(self, player_id):
        """Find a player created by the membership module, or None."""
        for player in self.data.get("players", []):
            if player["id"] == player_id:
                return player
        return None

    def player_name(self, player_id):
        """Rankings use player names; fall back to member names for older data."""
        player = self.find_player(player_id)
        if player is not None:
            return player["name"]
        return self.member_name(player_id)

    def player_choices(self, sport=None):
        """Dropdown text for ranking forms, optionally limited to one sport."""
        choices = []
        for player in self.data.get("players", []):
            if sport is None or player["sport"] == sport:
                choices.append(f"{player['id']} - {player['name']} ({player['sport']})")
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

class ProgramFormat:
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
        from coaching import CoachingTab
        from Finance import FinanceTab
        from membership import MembershipTab
        from PlayerRanking import RankingTab

        # 列表的顺序 = 左边标签的顺序。每做好一个模块，就加一行。
        self.tabs = [
            BookingTab(self.notebook, self.store, self.refresh_all),
            CoachingTab(self.notebook, self.store, self.refresh_all),
            FinanceTab(self.notebook, self.store, self.refresh_all),
            MembershipTab(self.notebook, self.store, self.refresh_all),
            RankingTab(self.notebook, self.store, self.refresh_all),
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
        # Refresh first: the ranking tab recalculates ratings while refreshing.
        # Save afterwards so those changes are written to disk too.
        for tab in self.tabs:
            tab.refresh()
        self.store.save()


if __name__ == "__main__":
    root = tk.Tk()
    app = ProgramFormat(root)
    root.mainloop()
