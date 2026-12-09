# Player Rankings & Ratings Module: logs casual game results to maintain internal
# leaderboard rankings for various games/sports.
# LEE MING XIAN

import tkinter as tk
from tkinter import ttk, messagebox

# import shared things from main.py
from Utils import (
    FONT_BOLD, FONT_TITLE,
    warn, parse_id, set_choices, make_table, open_calendar,
)

SPORTS = ["Badminton", "Table Tennis"]
START_RATING = 1000
K_FACTOR = 32


class RankingTab:
    def __init__(self, notebook, store, on_refresh):
        self.store = store
        self.on_refresh = on_refresh
        self.match_date = tk.StringVar(value=store.today)
        self.search_text = tk.StringVar()

        self.prepare_data()

        self.frame = ttk.Frame(notebook, padding=18)
        notebook.add(self.frame, text="  Player Rankings")
        self.build_ui()

    # ------------------------------------------------------------ data setup
    def prepare_data(self):
        data = self.store.data
        if "rankings" not in data:
            data["rankings"] = {}
        for sport in SPORTS:
            if sport not in data["rankings"]:
                data["rankings"][sport] = []

        if "matches" not in data:
            data["matches"] = []

        # keep a copy of the starting rankings (only the first time)
        if "base_rankings" not in data:
            data["base_rankings"] = {}
            for sport in SPORTS:
                data["base_rankings"][sport] = []
                for r in data["rankings"][sport]:
                    data["base_rankings"][sport].append({
                        "member": r["member"], "rating": r["rating"],
                        "won": r["won"], "lost": r["lost"], "drawn": r.get("drawn", 0)
                    })
    # ------------------------------------------------------------ UI
    def build_ui(self):
        ttk.Label(self.frame, text="Player Rankings & Ratings", font=FONT_TITLE).pack(anchor="w", pady=(0, 10))

        # leaderboard
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, 6))
        ttk.Label(top, text="Leaderboard for:", font=FONT_BOLD).pack(side="left")
        self.board_box = ttk.Combobox(top, values=SPORTS, state="readonly", width=15)
        self.board_box.current(0)
        self.board_box.pack(side="left", padx=6)
        self.board_box.bind("<<ComboboxSelected>>", self.show_leaderboard)

        self.board_table = make_table(
            self.frame, ("Rank", "Player", "Rating", "Played", "Won", "Lost", "Drawn", "Win %"),
            5, [60, 220, 100, 90, 80, 80, 80, 100])

        # match form (used for add and update)
        form = ttk.LabelFrame(self.frame, text="Match Details", padding=12)
        form.pack(fill="x", pady=(12, 4))

        labels = ["Sport", "Player 1", "Score 1", "Player 2", "Score 2", "Date"]
        for col, text in enumerate(labels):
            ttk.Label(form, text=text, style="Card.TLabel").grid(row=0, column=col, sticky="w", padx=6)

        self.sport_box = ttk.Combobox(form, values=SPORTS, state="readonly", width=14)
        self.sport_box.current(0)
        self.sport_box.grid(row=1, column=0, padx=6)

        self.p1_box = ttk.Combobox(form, state="readonly", width=22)
        self.p1_box.grid(row=1, column=1, padx=6)

        self.score1_entry = ttk.Entry(form, width=7)
        self.score1_entry.grid(row=1, column=2, padx=6)

        self.p2_box = ttk.Combobox(form, state="readonly", width=22)
        self.p2_box.grid(row=1, column=3, padx=6)

        self.score2_entry = ttk.Entry(form, width=7)
        self.score2_entry.grid(row=1, column=4, padx=6)

        ttk.Entry(form, textvariable=self.match_date, width=12, state="readonly").grid(row=1, column=5, padx=6)
        ttk.Button(
            form, text="Select Date", style="Primary.TButton",
            command=lambda: open_calendar(self.frame.winfo_toplevel(), self.match_date, self.store.today, self.do_nothing)
        ).grid(row=1, column=6, padx=6)

        ttk.Button(form, text="Record New Match", style="Primary.TButton", command=self.record_match).grid(row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(10, 0))
        ttk.Button(form, text="Update Selected Match", style="Primary.TButton", command=self.update_match).grid(row=2, column=2, columnspan=2, sticky="w", padx=6, pady=(10, 0))
        ttk.Button(form, text="Clear Form", style="Primary.TButton", command=self.clear_form).grid(row=2, column=4, columnspan=2, sticky="w", padx=6, pady=(10, 0))

        # match history, search and delete
        list_header = ttk.Frame(self.frame)
        list_header.pack(fill="x", pady=(12, 4))
        ttk.Label(list_header, text="Match History     Search:", font=FONT_BOLD).pack(side="left")
        ttk.Entry(list_header, textvariable=self.search_text, width=24).pack(side="left", padx=6)
        ttk.Button(list_header, text="Search", style="Primary.TButton", command=self.show_matches).pack(side="left")
        ttk.Button(list_header, text="Show All", style="Primary.TButton", command=self.clear_search).pack(side="left", padx=6)
        ttk.Button(list_header, text="Delete Selected Match", style="Danger.TButton", command=self.delete_match).pack(side="right")

        self.match_table = make_table(
            self.frame, ("ID", "Date", "Sport", "Player 1", "Score", "Player 2"),
            5, [70, 120, 140, 220, 120, 220])
        self.match_table.bind("<<TreeviewSelect>>", self.fill_form_from_selection)

    def do_nothing(self):
        pass

    # ------------------------------------------------------------ helpers
    def member_label(self, member_id):
        return "{} - {}".format(member_id, self.store.member_name(member_id))

    def find_match(self, match_id):
        for m in self.store.data["matches"]:
            if m["id"] == match_id:
                return m
        return None

    def sort_matches_by_date(self, matches):
        # simple bubble sort: oldest first (date, then id)
        items = []
        for m in matches:
            items.append(m)
        for i in range(len(items)):
            for j in range(len(items) - 1 - i):
                a = items[j]
                b = items[j + 1]
                if a["date"] > b["date"] or (a["date"] == b["date"] and a["id"] > b["id"]):
                    items[j], items[j + 1] = items[j + 1], items[j]
        return items

    def sort_players_by_rating(self, records):
        # simple bubble sort: highest rating first
        for i in range(len(records)):
            for j in range(len(records) - 1 - i):
                if records[j]["rating"] < records[j + 1]["rating"]:
                    records[j], records[j + 1] = records[j + 1], records[j]
        return records

    # ------------------------------------------------------------ Elo rating
    def recalculate_rankings(self):
        # Rebuild every leaderboard from the match list.
        # This way, editing or deleting a match always gives correct rankings.
        ordered = self.sort_matches_by_date(self.store.data["matches"])

        for sport in SPORTS:
            records = {}   # member id -> {"member", "rating", "won", "lost", "drawn"}
            # start from the saved starting rankings
            for r in self.store.data["base_rankings"][sport]:
                records[r["member"]] = {"member": r["member"], "rating": r["rating"],
                                        "won": r["won"], "lost": r["lost"], "drawn": r["drawn"]}
            for m in ordered:
                if m["sport"] != sport:
                    continue

                for pid in (m["p1"], m["p2"]):
                    if pid not in records:
                        records[pid] = {"member": pid, "rating": START_RATING, "won": 0, "lost": 0, "drawn": 0}

                a = records[m["p1"]]
                b = records[m["p2"]]

                # expected chance that player 1 wins
                expected_a = 1 / (1 + 10 ** ((b["rating"] - a["rating"]) / 400))

                if m["s1"] > m["s2"]:
                    result_a = 1
                    a["won"] += 1
                    b["lost"] += 1
                elif m["s1"] < m["s2"]:
                    result_a = 0
                    a["lost"] += 1
                    b["won"] += 1
                else:
                    result_a = 0.5
                    a["drawn"] += 1
                    b["drawn"] += 1

                change = K_FACTOR * (result_a - expected_a)
                a["rating"] += change
                b["rating"] -= change

            self.store.data["rankings"][sport] = self.sort_players_by_rating(list(records.values()))

    # ------------------------------------------------------------ show data
    def show_leaderboard(self, event=None):
        for row in self.board_table.get_children():
            self.board_table.delete(row)

        sport = self.board_box.get()
        for idx, r in enumerate(self.store.data["rankings"][sport]):
            played = r["won"] + r["lost"] + r["drawn"]
            win_percent = 0
            if played > 0:
                win_percent = r["won"] / played * 100
            tag = "even" if idx % 2 == 0 else "odd"
            values = (idx + 1, self.store.member_name(r["member"]), "{:.0f}".format(r["rating"]),
                      played, r["won"], r["lost"], r["drawn"], "{:.0f}%".format(win_percent))
            self.board_table.insert("", "end", values=values, tags=(tag,))

    def show_matches(self):
        for row in self.match_table.get_children():
            self.match_table.delete(row)

        keyword = self.search_text.get().strip().lower()
        newest_first = self.sort_matches_by_date(self.store.data["matches"])
        newest_first.reverse()

        count = 0
        for m in newest_first:
            name1 = self.store.member_name(m["p1"])
            name2 = self.store.member_name(m["p2"])
            if keyword == "" or keyword in name1.lower() or keyword in name2.lower() \
                or keyword in m["sport"].lower() or keyword in m["date"] \
                or keyword == str(m["id"]):                
                tag = "even" if count % 2 == 0 else "odd"
                values = (m["id"], m["date"], m["sport"], name1, "{} - {}".format(m["s1"], m["s2"]), name2)
                self.match_table.insert("", "end", iid=str(m["id"]), values=values, tags=(tag,))
                count += 1

    def clear_search(self):
        self.search_text.set("")
        self.show_matches()

    # ------------------------------------------------------------ form actions
    def read_form(self):
        # check everything in the form; return a dict, or None if something is wrong
        if self.p1_box.get() == "" or self.p2_box.get() == "":
            warn("Please register at least two members first.")
            return None

        p1 = parse_id(self.p1_box.get())
        p2 = parse_id(self.p2_box.get())
        if p1 == p2:
            warn("Player 1 and Player 2 must be different members.")
            return None

        try:
            s1 = int(self.score1_entry.get())
            s2 = int(self.score2_entry.get())
        except ValueError:
            warn("Scores must be whole numbers.")
            return None
        if s1 < 0 or s2 < 0:
            warn("Scores cannot be negative.")
            return None

        day = self.match_date.get()
        if day > self.store.today:
            warn("You cannot record a match in the future.")
            return None

        return {"sport": self.sport_box.get(), "date": day, "p1": p1, "p2": p2, "s1": s1, "s2": s2}

    def clear_form(self):
        self.score1_entry.delete(0, "end")
        self.score2_entry.delete(0, "end")
        self.match_date.set(self.store.today)

    def fill_form_from_selection(self, event=None):
        selected = self.match_table.selection()
        if not selected:
            return
        m = self.find_match(int(selected[0]))
        if m is None:
            return
        self.sport_box.set(m["sport"])
        self.p1_box.set(self.member_label(m["p1"]))
        self.p2_box.set(self.member_label(m["p2"]))
        self.score1_entry.delete(0, "end")
        self.score1_entry.insert(0, str(m["s1"]))
        self.score2_entry.delete(0, "end")
        self.score2_entry.insert(0, str(m["s2"]))
        self.match_date.set(m["date"])

    def record_match(self):
        form = self.read_form()
        if form is None:
            return
        form["id"] = self.store.new_id()
        self.store.data["matches"].append(form)
        messagebox.showinfo("Recorded", "Match #{} has been recorded.".format(form["id"]))
        self.clear_form()
        self.on_refresh()

    def update_match(self):
        selected = self.match_table.selection()
        if not selected:
            return warn("Select a match in the table first.")
        form = self.read_form()
        if form is None:
            return
        m = self.find_match(int(selected[0]))
        m.update(form)
        messagebox.showinfo("Updated", "Match #{} has been updated.".format(m["id"]))
        self.on_refresh()

    def delete_match(self):
        selected = self.match_table.selection()
        if not selected:
            return warn("Select a match in the table first.")
        m = self.find_match(int(selected[0]))
        if messagebox.askyesno("Delete match", "Delete match #{}? Rankings will be recalculated.".format(m["id"])):
            self.store.data["matches"].remove(m)
            self.on_refresh()

    # ------------------------------------------------------------ called by main.py
    def refresh(self):
        self.recalculate_rankings()

        people = []
        for member in self.store.data["members"]:
            people.append("{} - {}".format(member["id"], member["name"]))
        set_choices(self.p1_box, people)
        set_choices(self.p2_box, people)
        if self.p1_box.get() == self.p2_box.get() and len(people) > 1:
            self.p2_box.set(people[1])

        self.show_leaderboard()
        self.show_matches()
