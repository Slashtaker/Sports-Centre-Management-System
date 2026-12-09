# Player Rankings & Ratings Module: logs casual game results to maintain internal
# leaderboard rankings for various games/sports.
# LEE MING XIAN

import tkinter as tk
from datetime import date
from tkinter import ttk

from tkcalendar import DateEntry

# SPORTS and START_RATING are shared with the membership module.
from Utils import (
    FONT_BOLD,
    FONT_TITLE,
    SKY_PRIMARY,
    SPORTS,
    START_RATING,
    Tab,
    make_table,
    parse_id,
    set_choices,
)

K_FACTOR = 32


class RankingTab(Tab):
    """Player Rankings tab.

    Inheritance: builds on the shared Tab class for the frame, title, table
    clearing and pop-ups; overrides refresh() like every other module tab.

    The "players" list created by the membership module is the source of truth.
    Ranking records in "rankings" are rebuilt from the match history, then
    copied back into the player records so the membership table stays in sync.
    """

    def __init__(self, notebook, store, on_refresh):
        super().__init__(notebook, store, on_refresh, title="  Player Rankings")
        self.match_date = tk.StringVar(value=store.today)
        self.search_text = tk.StringVar()

        self.prepare_data()
        self.build_ui()

    # ------------------------------------------------------------ data setup
    def prepare_data(self):
        data = self.store.data
        data.setdefault("players", [])
        data.setdefault("matches", [])
        data.setdefault("rankings", {})
        data.setdefault("base_rankings", {})

        for sport in SPORTS:
            data["rankings"].setdefault(sport, [])
            # Keep a snapshot of the starting ratings, but only create it once.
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
            self.frame,
            ("Rank", "Player", "Rating", "Played", "Won", "Lost", "Drawn", "Win %"),
            5,
            [60, 220, 100, 90, 80, 80, 80, 100],
        )

        # match form (used for add and update)
        form = ttk.LabelFrame(self.frame, text="Match Details", padding=12)
        form.pack(fill="x", pady=(12, 4))

        labels = ["Sport", "Player 1", "Score 1", "Player 2", "Score 2", "Date"]
        for col, text in enumerate(labels):
            ttk.Label(form, text=text, style="Card.TLabel").grid(row=0, column=col, sticky="w", padx=6)

        self.sport_box = ttk.Combobox(form, values=SPORTS, state="readonly", width=14)
        self.sport_box.current(0)
        self.sport_box.grid(row=1, column=0, padx=6)
        self.sport_box.bind("<<ComboboxSelected>>", self.update_player_choices)

        self.p1_box = ttk.Combobox(form, values=[], state="readonly", width=22)
        self.p1_box.grid(row=1, column=1, padx=6)

        self.score1_entry = ttk.Entry(form, width=7)
        self.score1_entry.grid(row=1, column=2, padx=6)

        self.p2_box = ttk.Combobox(form, values=[], state="readonly", width=22)
        self.p2_box.grid(row=1, column=3, padx=6)

        self.score2_entry = ttk.Entry(form, width=7)
        self.score2_entry.grid(row=1, column=4, padx=6)

        # Same date picker style as the booking and finance tabs.
        self.match_date_entry = DateEntry(
            form,
            textvariable=self.match_date,
            width=12,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.match_date_entry.set_date(date.fromisoformat(self.store.today))
        self.match_date_entry.grid(row=1, column=5, padx=6)

        ttk.Button(form, text="Record New Match", style="Primary.TButton",
                   command=self.record_match).grid(row=2, column=0, columnspan=2, sticky="w", padx=6, pady=(10, 0))
        ttk.Button(form, text="Update Selected Match", style="Primary.TButton",
                   command=self.update_match).grid(row=2, column=2, columnspan=2, sticky="w", padx=6, pady=(10, 0))
        ttk.Button(form, text="Clear Form", style="Primary.TButton",
                   command=self.clear_form).grid(row=2, column=4, columnspan=2, sticky="w", padx=6, pady=(10, 0))

        # match history, search and delete
        list_header = ttk.Frame(self.frame)
        list_header.pack(fill="x", pady=(12, 4))
        ttk.Label(list_header, text="Match History     Search:", font=FONT_BOLD).pack(side="left")
        ttk.Entry(list_header, textvariable=self.search_text, width=24).pack(side="left", padx=6)
        ttk.Button(list_header, text="Search", style="Primary.TButton",
                   command=self.show_matches).pack(side="left")
        ttk.Button(list_header, text="Show All", style="Primary.TButton",
                   command=self.clear_search).pack(side="left", padx=6)
        ttk.Button(list_header, text="Delete Selected Match", style="Danger.TButton",
                   command=self.delete_match).pack(side="right")

        self.match_table = make_table(
            self.frame,
            ("ID", "Date", "Sport", "Player 1", "Score", "Player 2"),
            5,
            [70, 120, 140, 220, 120, 220],
        )
        self.match_table.bind("<<TreeviewSelect>>", self.fill_form_from_selection)

    # ------------------------------------------------------------ helpers
    def player_label(self, player_id):
        return "{} - {}".format(player_id, self.store.player_name(player_id))

    def find_match(self, match_id):
        for match in self.store.data["matches"]:
            if match["id"] == match_id:
                return match
        return None

    def sort_matches_by_date(self, matches):
        """Simple bubble sort: oldest first (date, then id)."""
        items = []
        for match in matches:
            items.append(match)
        for i in range(len(items)):
            for j in range(len(items) - 1 - i):
                a = items[j]
                b = items[j + 1]
                if a["date"] > b["date"] or (a["date"] == b["date"] and a["id"] > b["id"]):
                    items[j], items[j + 1] = items[j + 1], items[j]
        return items

    def sort_players_by_rating(self, records):
        """Simple bubble sort: highest rating first."""
        for i in range(len(records)):
            for j in range(len(records) - 1 - i):
                if records[j]["rating"] < records[j + 1]["rating"]:
                    records[j], records[j + 1] = records[j + 1], records[j]
        return records

    # ------------------------------------------------------------ Elo rating
    def recalculate_rankings(self):
        """Rebuild every leaderboard from the match list and sync the players."""
        ordered = self.sort_matches_by_date(self.store.data["matches"])

        for sport in SPORTS:
            records = {}
            # Start from the saved starting rankings.
            for record in self.store.data["base_rankings"][sport]:
                records[record["member"]] = {
                    "member": record["member"], "rating": record["rating"],
                    "won": record["won"], "lost": record["lost"], "drawn": record["drawn"],
                }

            # Players not in the starting snapshot must start fresh each replay.
            # Using their current rating here would apply every saved match again
            # whenever the tab refreshes.
            for player in self.store.data["players"]:
                if player["sport"] != sport or player["id"] in records:
                    continue
                records[player["id"]] = {
                    "member": player["id"], "rating": START_RATING,
                    "won": 0, "lost": 0, "drawn": 0,
                }

            for match in ordered:
                if match["sport"] != sport:
                    continue

                for player_id in (match["p1"], match["p2"]):
                    if player_id not in records:
                        records[player_id] = {
                            "member": player_id, "rating": START_RATING,
                            "won": 0, "lost": 0, "drawn": 0,
                        }

                a = records[match["p1"]]
                b = records[match["p2"]]

                # Expected chance that player 1 wins.
                expected_a = 1 / (1 + 10 ** ((b["rating"] - a["rating"]) / 400))

                if match["s1"] > match["s2"]:
                    result_a = 1
                    a["won"] += 1
                    b["lost"] += 1
                elif match["s1"] < match["s2"]:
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

            ranked = self.sort_players_by_rating(list(records.values()))
            self.store.data["rankings"][sport] = ranked

            # Copy the new rating back to the membership player records.
            for record in ranked:
                player = self.store.find_player(record["member"])
                if player is not None:
                    player["rating"] = record["rating"]
                    player["wins"] = record["won"]
                    player["losses"] = record["lost"]
                    player["draws"] = record["drawn"]

    # ------------------------------------------------------------ show data
    def show_leaderboard(self, _event=None):
        self.clear_table(self.board_table)

        sport = self.board_box.get()
        for idx, record in enumerate(self.store.data["rankings"][sport]):
            played = record["won"] + record["lost"] + record["drawn"]
            win_percent = 0
            if played > 0:
                win_percent = record["won"] / played * 100
            tag = "even" if idx % 2 == 0 else "odd"
            values = (
                idx + 1,
                self.store.player_name(record["member"]),
                "{:.0f}".format(record["rating"]),
                played, record["won"], record["lost"], record["drawn"],
                "{:.0f}%".format(win_percent),
            )
            self.board_table.insert("", "end", values=values, tags=(tag,))

    def show_matches(self):
        self.clear_table(self.match_table)

        keyword = self.search_text.get().strip().lower()
        newest_first = self.sort_matches_by_date(self.store.data["matches"])
        newest_first.reverse()

        count = 0
        for match in newest_first:
            name1 = self.store.player_name(match["p1"])
            name2 = self.store.player_name(match["p2"])
            if (keyword == "" or keyword in name1.lower() or keyword in name2.lower()
                    or keyword in match["sport"].lower() or keyword in match["date"]
                    or keyword == str(match["id"])):
                tag = "even" if count % 2 == 0 else "odd"
                values = (match["id"], match["date"], match["sport"], name1,
                          "{} - {}".format(match["s1"], match["s2"]), name2)
                self.match_table.insert("", "end", iid=str(match["id"]), values=values, tags=(tag,))
                count += 1

    def clear_search(self):
        self.search_text.set("")
        self.show_matches()

    # ------------------------------------------------------------ form actions
    def read_form(self):
        """Check the form; return a match dictionary, or None if it is invalid."""
        sport = self.sport_box.get()
        people = self.store.player_choices(sport)
        if len(people) < 2:
            self.show_warning("Add at least two " + sport + " players in the Membership tab first.")
            return None
        if self.p1_box.get() == "" or self.p2_box.get() == "":
            self.show_warning("Please choose two players.")
            return None

        p1 = parse_id(self.p1_box.get())
        p2 = parse_id(self.p2_box.get())
        eligible_ids = {
            player["id"] for player in self.store.data["players"]
            if player["sport"] == sport
        }
        if p1 not in eligible_ids or p2 not in eligible_ids:
            self.show_warning("Both players must be registered for the selected sport.")
            return None
        if p1 == p2:
            self.show_warning("Player 1 and Player 2 must be different players.")
            return None

        try:
            s1 = int(self.score1_entry.get())
            s2 = int(self.score2_entry.get())
        except ValueError:
            self.show_warning("Scores must be whole numbers.")
            return None
        if s1 < 0 or s2 < 0:
            self.show_warning("Scores cannot be negative.")
            return None

        day = self.match_date.get()
        if day > self.store.today:
            self.show_warning("You cannot record a match in the future.")
            return None

        return {"sport": self.sport_box.get(), "date": day,
                "p1": p1, "p2": p2, "s1": s1, "s2": s2}

    def clear_form(self):
        self.score1_entry.delete(0, "end")
        self.score2_entry.delete(0, "end")
        self.match_date.set(self.store.today)

    def fill_form_from_selection(self, _event=None):
        selected = self.match_table.selection()
        if not selected:
            return
        match = self.find_match(int(selected[0]))
        if match is None:
            return
        self.sport_box.set(match["sport"])
        self.p1_box.set(self.player_label(match["p1"]))
        self.p2_box.set(self.player_label(match["p2"]))
        self.score1_entry.delete(0, "end")
        self.score1_entry.insert(0, str(match["s1"]))
        self.score2_entry.delete(0, "end")
        self.score2_entry.insert(0, str(match["s2"]))
        self.match_date.set(match["date"])

    def record_match(self):
        form = self.read_form()
        if form is None:
            return
        form["id"] = self.store.new_id()
        self.store.data["matches"].append(form)
        self.show_info("Recorded", "Match #{} has been recorded.".format(form["id"]))
        self.clear_form()
        self.on_refresh()

    def update_match(self):
        selected = self.match_table.selection()
        if not selected:
            return self.show_warning("Select a match in the table first.")
        form = self.read_form()
        if form is None:
            return
        match = self.find_match(int(selected[0]))
        if match is None:
            return self.show_warning("That match no longer exists.")
        match.update(form)
        self.show_info("Updated", "Match #{} has been updated.".format(match["id"]))
        self.on_refresh()

    def delete_match(self):
        selected = self.match_table.selection()
        if not selected:
            return self.show_warning("Select a match in the table first.")
        match = self.find_match(int(selected[0]))
        if match is None:
            return
        if self.ask_yes_no("Delete match", "Delete match #{}? Rankings will be recalculated.".format(match["id"])):
            self.store.data["matches"].remove(match)
            self.on_refresh()

    # ------------------------------------------------------------ called by main.py
    def update_player_choices(self, _event=None):
        """Limit match-form choices to players registered for the selected sport."""
        people = self.store.player_choices(self.sport_box.get())
        set_choices(self.p1_box, people)
        set_choices(self.p2_box, people)
        if len(people) > 1 and self.p1_box.get() == self.p2_box.get():
            self.p2_box.set(people[1])

    def refresh(self):
        """Override Tab.refresh(): recalculate ratings and redraw both tables."""
        self.recalculate_rankings()
        self.update_player_choices()

        self.show_leaderboard()
        self.show_matches()
