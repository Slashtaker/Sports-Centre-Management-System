
import json
import tkinter as tk
from copy import deepcopy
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
        tomorrow = self.days_from_now(1)
        return {
            "next_id": 36,
            "members": [
                {"id": 1, "name": "Aiman Hakim", "phone": "012-3456789", "dob": "2001-03-12", "plan": "Monthly", "expires": self.days_from_now(20)},
                {"id": 2, "name": "Mei Ling Tan", "phone": "013-2223344", "dob": "1995-07-30", "plan": "VIP", "expires": self.days_from_now(200)},
                {"id": 3, "name": "Ravi Kumar", "phone": "016-7788990", "dob": "1988-01-05", "plan": "Annual", "expires": self.days_from_now(90)},
                {"id": 4, "name": "Siti Aminah", "phone": "011-5566778", "dob": "2008-09-14", "plan": "Pay-As-You-Go", "expires": "-"},
                {"id": 5, "name": "Nur Aisyah", "phone": "012-6677889", "dob": "1999-05-18", "plan": "Monthly", "expires": self.days_from_now(25)},
                {"id": 6, "name": "Daniel Wong", "phone": "011-2233445", "dob": "2010-04-22", "plan": "Youth", "expires": self.days_from_now(30)},
                {"id": 7, "name": "Faridah Omar", "phone": "016-3344556", "dob": "1960-02-10", "plan": "Senior", "expires": self.days_from_now(120)},
                {"id": 8, "name": "Jason Lee", "phone": "013-4455667", "dob": "1992-11-03", "plan": "Family", "expires": self.days_from_now(180)},
                {"id": 9, "name": "Aisha Rahman", "phone": "017-5566778", "dob": "1985-08-27", "plan": "Annual", "expires": self.days_from_now(300)},
                {"id": 10, "name": "Kumar Selvan", "phone": "018-6677889", "dob": "1990-06-15", "plan": "Pay-As-You-Go", "expires": "-"},
            ],
            "bookings": [
                {"id": 31, "court": "B1", "date": self.today, "start": 18, "hours": 2, "member": 1, "paid": 36.0},
                {"id": 32, "court": "T1", "date": self.today, "start": 20, "hours": 1, "member": 0, "paid": 80.0},
                {"id": 33, "court": "B2", "date": self.today, "start": 10, "hours": 2, "member": 5, "paid": 36.0},
                {"id": 34, "court": "T2", "date": self.today, "start": 15, "hours": 1, "member": 7, "paid": 68.0},
                {"id": 35, "court": "B3", "date": tomorrow, "start": 9, "hours": 2, "member": 8, "paid": 34.0},
                {"id": 36, "court": "T1", "date": tomorrow, "start": 17, "hours": 1, "member": 0, "paid": 80.0},
            ],
            "payments": [
                {"date": self.today, "category": "Court Rental", "amount": 36.0, "reference": "Booking #31"},
                {"date": self.today, "category": "Court Rental", "amount": 80.0, "reference": "Booking #32"},
                {"date": self.today, "category": "Court Rental", "amount": 36.0, "reference": "Booking #33"},
                {"date": self.today, "category": "Court Rental", "amount": 68.0, "reference": "Booking #34"},
                {"date": tomorrow, "category": "Court Rental", "amount": 34.0, "reference": "Booking #35"},
                {"date": tomorrow, "category": "Court Rental", "amount": 80.0, "reference": "Booking #36"},
                {"date": self.today, "category": "Membership", "amount": 60.0, "reference": "Member #5 (Monthly)"},
                {"date": self.today, "category": "Membership", "amount": 40.0, "reference": "Member #6 (Youth)"},
                {"date": self.today, "category": "Membership", "amount": 40.0, "reference": "Member #7 (Senior)"},
                {"date": self.today, "category": "Membership", "amount": 150.0, "reference": "Member #8 (Family)"},
                {"date": self.today, "category": "Membership", "amount": 600.0, "reference": "Member #9 (Annual)"},
                {"date": self.today, "category": "Retail", "amount": 15.0, "reference": "POS sale - Walk-in guest (cash)"},
                {"date": self.days_from_now(-1), "category": "Retail", "amount": 18.0, "reference": "POS sale - Aiman Hakim (card)"},
            ],
            "products": [
                {"id": 1, "name": "Mineral Water", "price": 2.0, "stock": 50},
                {"id": 2, "name": "Isotonic Drink", "price": 4.0, "stock": 40},
                {"id": 3, "name": "Protein Bar", "price": 5.5, "stock": 28},
                {"id": 4, "name": "Sports Towel", "price": 18.0, "stock": 15},
                {"id": 5, "name": "Shuttlecock Tube", "price": 32.0, "stock": 12},
            ],
            "players": [
                {"id": 11, "name": "Nur Aisyah", "sport": "Badminton", "member": 5, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-60)},
                {"id": 12, "name": "Daniel Wong", "sport": "Badminton", "member": 6, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-45)},
                {"id": 13, "name": "Jason Lee", "sport": "Tennis", "member": 8, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-50)},
                {"id": 14, "name": "Aisha Rahman", "sport": "Tennis", "member": 9, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-35)},
                {"id": 15, "name": "Faridah Omar", "sport": "Futsal", "member": 7, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-40)},
                {"id": 16, "name": "Kumar Selvan", "sport": "Futsal", "member": 10, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-30)},
                {"id": 17, "name": "Grace Lim", "sport": "Swimming", "member": 0, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-55)},
                {"id": 18, "name": "Aiman Hakim", "sport": "Swimming", "member": 1, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-25)},
                {"id": 19, "name": "Siti Aminah", "sport": "Table Tennis", "member": 4, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-48)},
                {"id": 20, "name": "Ravi Kumar", "sport": "Table Tennis", "member": 3, "rating": 1000, "wins": 0, "losses": 0, "draws": 0, "joined": self.days_from_now(-32)},
            ],
            "matches": [
                {"id": 21, "sport": "Badminton", "date": self.days_from_now(-4), "p1": 11, "p2": 12, "s1": 21, "s2": 16},
                {"id": 22, "sport": "Badminton", "date": self.days_from_now(-1), "p1": 12, "p2": 11, "s1": 18, "s2": 21},
                {"id": 23, "sport": "Tennis", "date": self.days_from_now(-4), "p1": 13, "p2": 14, "s1": 6, "s2": 4},
                {"id": 24, "sport": "Tennis", "date": self.today, "p1": 14, "p2": 13, "s1": 7, "s2": 5},
                {"id": 25, "sport": "Futsal", "date": self.days_from_now(-3), "p1": 15, "p2": 16, "s1": 3, "s2": 2},
                {"id": 26, "sport": "Futsal", "date": self.days_from_now(-1), "p1": 16, "p2": 15, "s1": 1, "s2": 0},
                {"id": 27, "sport": "Swimming", "date": self.days_from_now(-2), "p1": 17, "p2": 18, "s1": 25, "s2": 20},
                {"id": 28, "sport": "Swimming", "date": self.today, "p1": 17, "p2": 18, "s1": 18, "s2": 18},
                {"id": 29, "sport": "Table Tennis", "date": self.days_from_now(-4), "p1": 19, "p2": 20, "s1": 11, "s2": 5},
                {"id": 30, "sport": "Table Tennis", "date": self.days_from_now(-1), "p1": 20, "p2": 19, "s1": 11, "s2": 9},
            ],
            "rankings": {sport: [] for sport in SPORTS},
            "base_rankings": {sport: [] for sport in SPORTS},
        }

    def __get_data(self) -> dict[str, Any]:
        """Return the internal data for store methods only."""
        if self.__data is None:
            self.__data = self.load()
        return self.__data

    @property
    def data(self) -> dict[str, Any]:
        """Return a snapshot so callers cannot change stored data accidentally."""
        return deepcopy(self.__get_data())

    @data.setter
    def data(self, new_data: dict[str, Any]) -> None:
        if not isinstance(new_data, dict):
            raise TypeError("Data must be a dictionary.")
        self.__data = deepcopy(new_data)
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
                json.dump(self.__get_data(), file, indent=1, ensure_ascii=False)

    def new_id(self) -> int:
        data = self.__get_data()
        next_id = data["next_id"]
        if not isinstance(next_id, int):
            raise TypeError("next_id must be an integer.")
        next_id += 1
        data["next_id"] = next_id
        return next_id

    def add_payment(self, category, amount, reference):
        self.__get_data()["payments"].append({
            "date": self.today, "category": category,
            "amount": amount, "reference": reference,
        })

    def ensure_finance_data(self):
        """Create finance collections for older data files."""
        data = self.__get_data()
        data.setdefault("products", [])
        data.setdefault("payments", [])

    def ensure_membership_data(self):
        """Create the player collection for older data files."""
        self.__get_data().setdefault("players", [])

    def prepare_ranking_data(self):
        """Create ranking collections and snapshot any legacy starting ratings."""
        data = self.__get_data()
        data.setdefault("players", [])
        data.setdefault("matches", [])
        data.setdefault("rankings", {})
        data.setdefault("base_rankings", {})

        for sport in SPORTS:
            data["rankings"].setdefault(sport, [])
            if sport not in data["base_rankings"]:
                data["base_rankings"][sport] = []
                for record in data["rankings"][sport]:
                    data["base_rankings"][sport].append({
                        "member": record["member"],
                        "rating": record["rating"],
                        "won": record.get("won", 0),
                        "lost": record.get("lost", 0),
                        "drawn": record.get("drawn", 0),
                    })

    def member_name(self, member_id):
        if member_id == 0:
            return "Walk-in guest"
        for member in self.__get_data()["members"]:
            if member["id"] == member_id:
                return member["name"]
        return "Unknown"

    def find_member(self, member_id):
        for member in self.__get_data()["members"]:
            if member["id"] == member_id:
                return deepcopy(member)
        return None

    def member_discount(self, member_id):
        for member in self.__get_data()["members"]:
            if (member["id"] == member_id
                    and (member["expires"] == "-" or member["expires"] >= self.today)):
                return PLANS[member["plan"]][1]
        return 0

    def member_choices(self):
        choices = ["0 - Walk-in guest"]
        for member in self.__get_data()["members"]:
            choices.append(f"{member['id']} - {member['name']}")
        return choices

    def add_member(self, member):
        member_record = deepcopy(member)
        member_record["id"] = self.new_id()
        self.__get_data()["members"].append(member_record)
        return member_record["id"]

    def update_member_expiry(self, member_id, expires):
        member = self.find_member(member_id)
        if member is None:
            return False
        for record in self.__get_data()["members"]:
            if record["id"] == member_id:
                record["expires"] = expires
                return True
        return False

    def delete_member(self, member_id):
        data = self.__get_data()
        for member in data["members"]:
            if member["id"] == member_id:
                data["members"].remove(member)
                # Keep ranking history but unlink the player from the member.
                for player in data.get("players", []):
                    if player["member"] == member_id:
                        player["member"] = 0
                return True
        return False

    def find_player(self, player_id):
        """Find a player created by the membership module, or None."""
        for player in self.__get_data().get("players", []):
            if player["id"] == player_id:
                return deepcopy(player)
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
        for player in self.__get_data().get("players", []):
            if sport is None or player["sport"] == sport:
                choices.append(f"{player['id']} - {player['name']} ({player['sport']})")
        return choices

    def add_player(self, player):
        player_record = deepcopy(player)
        player_record["id"] = self.new_id()
        self.__get_data().setdefault("players", []).append(player_record)
        return player_record["id"]

    def delete_player(self, player_id):
        players = self.__get_data().setdefault("players", [])
        for player in players:
            if player["id"] == player_id:
                players.remove(player)
                return True
        return False

    def find_match(self, match_id):
        for match in self.__get_data().setdefault("matches", []):
            if match["id"] == match_id:
                return deepcopy(match)
        return None

    def add_match(self, match):
        match_record = deepcopy(match)
        match_record["id"] = self.new_id()
        self.__get_data().setdefault("matches", []).append(match_record)
        return deepcopy(match_record)

    def update_match(self, match_id, changes):
        for match in self.__get_data().setdefault("matches", []):
            if match["id"] == match_id:
                match.update(deepcopy(changes))
                match["id"] = match_id
                return True
        return False

    def delete_match(self, match_id):
        matches = self.__get_data().setdefault("matches", [])
        for match in matches:
            if match["id"] == match_id:
                matches.remove(match)
                return True
        return False

    def save_rankings(self, sport, ranked):
        """Save a leaderboard and copy its results into the matching players."""
        data = self.__get_data()
        data["rankings"][sport] = deepcopy(ranked)
        for record in ranked:
            for player in data["players"]:
                if player["id"] == record["member"]:
                    player["rating"] = record["rating"]
                    player["wins"] = record["won"]
                    player["losses"] = record["lost"]
                    player["draws"] = record["drawn"]
                    break

    def complete_retail_sale(self, cart, reference):
        """Check stock and record a complete retail sale as one store operation."""
        products = self.__get_data()["products"]
        selected = []
        requested = {}
        for product_id, quantity in cart:
            product = next((item for item in products if item["id"] == product_id), None)
            if product is None:
                raise ValueError("A product in the cart is no longer available.")
            already_requested = requested.get(product_id, 0)
            if quantity < 1 or quantity + already_requested > product["stock"]:
                raise ValueError("Not enough " + product["name"] + " in stock.")
            requested[product_id] = already_requested + quantity
            selected.append((product, quantity))

        total = 0.0
        lines = []
        for product, quantity in selected:
            amount = product["price"] * quantity
            total += amount
            lines.append((product["name"], quantity, amount))
        for product, quantity in selected:
            product["stock"] -= quantity
        self.add_payment("Retail", total, reference)
        return total, lines

    def find_booking(self, court_id, day, hour):
        for booking in self.__get_data()["bookings"]:
            if (booking["court"] == court_id and booking["date"] == day
                    and booking["start"] <= hour < booking["start"] + booking["hours"]):
                return deepcopy(booking)
        return None

    def get_booking(self, booking_id):
        for booking in self.__get_data()["bookings"]:
            if booking["id"] == booking_id:
                return deepcopy(booking)
        return None

    def create_booking(self, court_id, day, start, hrs, member_id, price):
        booking_id = self.new_id()
        booking = {
            "id": booking_id, "court": court_id, "date": day,
            "start": start, "hours": hrs, "member": member_id, "paid": price,
        }
        self.__get_data()["bookings"].append(booking)
        self.add_payment("Court Rental", price, f"Booking #{booking_id}")
        return booking_id

    def cancel_booking(self, booking_id):
        bookings = self.__get_data()["bookings"]
        for booking in bookings:
            if booking["id"] == booking_id:
                bookings.remove(booking)
                self.add_payment("Court Rental", -booking["paid"], f"Refund #{booking_id}")
                return True
        return False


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
