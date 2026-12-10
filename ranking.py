"""
Module 4: Player Rankings & Ratings Module
Description:
    Logs casual match results across sports and dynamically computes internal
    player ratings, win/loss records, and leaderboard standings with full CRUD
    and CSV leaderboard export.
"""
import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from Utils import (
    FONT_BOLD,
    FONT_TITLE,
    Tab,
    make_table,
    parse_id,
    set_choices,
)

SPORTS = ("Badminton", "Futsal", "Tennis", "Swimming")


def rating_delta(outcome):
    """Return rating points delta for a match outcome using match-case."""
    match outcome:
        case "win":
            return 25
        case "draw":
            return 5
        case "loss":
            return -15
        case _:
            return 0


class RankingTab(Tab):
    """Casual Game Logger & Internal Leaderboard Ratings tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__editing_match_id = None
        self.sport_var = tk.StringVar(value="Badminton")
        self.player_a_var = tk.StringVar()
        self.player_b_var = tk.StringVar()
        self.score_a_var = tk.StringVar(value="21")
        self.score_b_var = tk.StringVar(value="15")
        self.board_sport_var = tk.StringVar(value="All Sports")
        self.search_player_var = tk.StringVar()

        super().__init__(notebook, store, on_refresh, title="  Player Rankings")
        self.build_ui()

    @property
    def editing_match_id(self):
        """Return currently edited match ID, or None in create mode."""
        return self.__editing_match_id

    @editing_match_id.setter
    def editing_match_id(self, value):
        self.__editing_match_id = value
        if hasattr(self, "save_btn"):
            self.save_btn.config(text="Record Match" if value is None else f"Update #{value}")

    def build_ui(self):
        """Construct the Player Rankings & Match Logger UI."""
        header = ttk.Frame(self.frame)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Player Rankings & Casual Match Logs", font=FONT_TITLE).pack(side="left")
        ttk.Label(header, text="Base Rating: 1000 pts  •  Win: +25 pts  •  Draw: +5 pts  •  Loss: -15 pts", style="Muted.TLabel").pack(side="right", pady=(6, 0))

        form = ttk.LabelFrame(self.frame, text="Log / Edit Casual Match Result", padding=12)
        form.pack(fill="x", pady=4)

        ttk.Label(form, text="Sport", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=6)
        ttk.Combobox(form, textvariable=self.sport_var, values=list(SPORTS), state="readonly", width=13).grid(row=1, column=0, padx=6, pady=(3, 0))

        ttk.Label(form, text="Player A", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=6)
        self.pa_box = ttk.Combobox(form, textvariable=self.player_a_var, state="readonly", width=21)
        self.pa_box.grid(row=1, column=1, padx=6, pady=(3, 0))

        ttk.Label(form, text="Score A", style="CardBold.TLabel").grid(row=0, column=2, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.score_a_var, width=7).grid(row=1, column=2, padx=6, pady=(3, 0))

        ttk.Label(form, text="Player B", style="CardBold.TLabel").grid(row=0, column=3, sticky="w", padx=6)
        self.pb_box = ttk.Combobox(form, textvariable=self.player_b_var, state="readonly", width=21)
        self.pb_box.grid(row=1, column=3, padx=6, pady=(3, 0))

        ttk.Label(form, text="Score B", style="CardBold.TLabel").grid(row=0, column=4, sticky="w", padx=6)
        ttk.Entry(form, textvariable=self.score_b_var, width=7).grid(row=1, column=4, padx=6, pady=(3, 0))

        self.save_btn = ttk.Button(form, text="Record Match", style="Primary.TButton", command=self.save_match)
        self.save_btn.grid(row=1, column=5, padx=8)

        ttk.Button(form, text="Reset", style="Ghost.TButton", command=self.reset_form).grid(row=1, column=6, padx=2)

        lbar = ttk.Frame(self.frame)
        lbar.pack(fill="x", pady=(12, 4))
        ttk.Label(lbar, text="Internal Leaderboard", font=FONT_BOLD).pack(side="left")

        ttk.Label(lbar, text="Sport Filter:", font=FONT_BOLD).pack(side="left", padx=(16, 4))
        sbox = ttk.Combobox(lbar, textvariable=self.board_sport_var, values=["All Sports"] + list(SPORTS), state="readonly", width=14)
        sbox.pack(side="left")
        sbox.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        ttk.Label(lbar, text="Search Player:", font=FONT_BOLD).pack(side="left", padx=(12, 4))
        ttk.Entry(lbar, textvariable=self.search_player_var, width=18).pack(side="left")
        self.search_player_var.trace_add("write", lambda *_a: self.refresh_leaderboard())

        ttk.Button(lbar, text="Export Leaderboard CSV", style="Ghost.TButton", command=self.export_leaderboard_csv).pack(side="right")

        self.board_table = make_table(
            self.frame,
            ("Rank", "Player", "Matches", "Wins", "Draws", "Losses", "Rating"),
            5,
            [70, 230, 100, 90, 90, 90, 120],
        )

        mbar = ttk.Frame(self.frame)
        mbar.pack(fill="x", pady=(12, 4))
        ttk.Label(mbar, text="Logged Match History", font=FONT_BOLD).pack(side="left")
        ttk.Button(mbar, text="Delete Match", style="Danger.TButton", command=self.delete_match).pack(side="right")
        ttk.Button(mbar, text="Edit Score", style="Secondary.TButton", command=self.edit_match).pack(side="right", padx=(0, 6))

        self.match_table = make_table(
            self.frame,
            ("ID", "Date", "Sport", "Player A", "Score", "Player B", "Winner"),
            5,
            [60, 110, 110, 180, 95, 180, 160],
        )

    def reset_form(self):
        self.editing_match_id = None
        self.score_a_var.set("21")
        self.score_b_var.set("15")

    def save_match(self):
        try:
            pa = parse_id(self.player_a_var.get())
            pb = parse_id(self.player_b_var.get())
            sa = int(self.score_a_var.get().strip())
            sb = int(self.score_b_var.get().strip())
        except ValueError:
            return self.show_warning("Scores must be valid non-negative integers.")

        if pa == 0 or pb == 0:
            return self.show_warning("Please select two registered members.")
        if pa == pb:
            return self.show_warning("Player A and Player B must be different members.")
        if sa < 0 or sb < 0:
            return self.show_warning("Scores cannot be negative.")

        sport = self.sport_var.get()
        if self.editing_match_id is not None:
            mid = self.editing_match_id
            for item in self.store.data["matches"]:
                if item["id"] == mid:
                    item["sport"] = sport
                    item["player_a"] = pa
                    item["player_b"] = pb
                    item["score_a"] = sa
                    item["score_b"] = sb
                    break
            self.reset_form()
            self.show_info("Match Updated", f"Match #{mid} updated.")
        else:
            mid = self.store.new_id()
            self.store.data["matches"].append({
                "id": mid,
                "sport": sport,
                "date": self.store.today,
                "player_a": pa,
                "player_b": pb,
                "score_a": sa,
                "score_b": sb,
            })
            self.reset_form()
            self.show_info("Match Recorded", f"Match #{mid} logged and leaderboard updated.")

        self.on_refresh()

    def edit_match(self):
        sel = self.match_table.selection()
        if not sel:
            return self.show_warning("Select a match row first.")
        mid = int(sel[0])
        for item in self.store.data["matches"]:
            if item["id"] == mid:
                self.editing_match_id = mid
                self.sport_var.set(item["sport"])
                self.pa_box.set(f"{item['player_a']} - {self.store.member_name(item['player_a'])}")
                self.pb_box.set(f"{item['player_b']} - {self.store.member_name(item['player_b'])}")
                self.score_a_var.set(str(item["score_a"]))
                self.score_b_var.set(str(item["score_b"]))
                return

    def delete_match(self):
        sel = self.match_table.selection()
        if not sel:
            return self.show_warning("Select a match to delete.")
        mid = int(sel[0])
        for item in self.store.data["matches"]:
            if item["id"] == mid:
                if messagebox.askyesno("Delete Match", f"Remove match #{mid}?"):
                    self.store.data["matches"].remove(item)
                    if self.editing_match_id == mid:
                        self.reset_form()
                    self.on_refresh()
                return

    def _compute_rankings(self):
        """Calculate sorted leaderboard statistics for the active sport filter."""
        sport_filter = self.board_sport_var.get()
        stats = {
            m["id"]: {"name": m["name"], "played": 0, "w": 0, "d": 0, "l": 0, "rating": 1000}
            for m in self.store.data["members"]
        }

        for match_rec in self.store.data["matches"]:
            if sport_filter != "All Sports" and match_rec["sport"] != sport_filter:
                continue
            pa, pb = match_rec["player_a"], match_rec["player_b"]
            sa, sb = match_rec["score_a"], match_rec["score_b"]
            if pa not in stats or pb not in stats:
                continue

            stats[pa]["played"] += 1
            stats[pb]["played"] += 1
            if sa > sb:
                stats[pa]["w"] += 1
                stats[pa]["rating"] += rating_delta("win")
                stats[pb]["l"] += 1
                stats[pb]["rating"] = max(100, stats[pb]["rating"] + rating_delta("loss"))
            elif sb > sa:
                stats[pb]["w"] += 1
                stats[pb]["rating"] += rating_delta("win")
                stats[pa]["l"] += 1
                stats[pa]["rating"] = max(100, stats[pa]["rating"] + rating_delta("loss"))
            else:
                stats[pa]["d"] += 1
                stats[pb]["d"] += 1
                stats[pa]["rating"] += rating_delta("draw")
                stats[pb]["rating"] += rating_delta("draw")

        return sorted(stats.values(), key=lambda x: (-x["rating"], -x["w"], x["name"]))

    def export_leaderboard_csv(self):
        """Export current leaderboard standings to a CSV file."""
        ranked = self._compute_rankings()
        sport_tag = self.board_sport_var.get().lower().replace(" ", "_")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"leaderboard_{sport_tag}_{self.store.today}.csv",
            title="Export Player Leaderboard",
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Rank", "Player", "Matches", "Wins", "Draws", "Losses", "Rating"])
                for pos, row in enumerate(ranked, start=1):
                    writer.writerow([pos, row["name"], row["played"], row["w"], row["d"], row["l"], row["rating"]])
            self.show_info("Exported", f"Leaderboard saved to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Failed to export leaderboard:\n{exc}")

    def refresh_leaderboard(self):
        self.clear_table(self.board_table)
        kw = self.search_player_var.get().strip().lower()
        ranked = self._compute_rankings()

        rank = 1
        idx = 0
        while idx < len(ranked):
            row = ranked[idx]
            if not kw or kw in row["name"].lower():
                tag = "even" if rank % 2 == 0 else "odd"
                self.board_table.insert(
                    "",
                    "end",
                    values=(f"#{rank}", row["name"], row["played"], row["w"], row["d"], row["l"], f"{row['rating']} pts"),
                    tags=(tag,),
                )
            rank += 1
            idx += 1

    def refresh_matches(self):
        self.clear_table(self.match_table)
        sport_filter = self.board_sport_var.get()
        idx = 0
        for m in reversed(self.store.data["matches"]):
            if sport_filter != "All Sports" and m["sport"] != sport_filter:
                continue
            name_a = self.store.member_name(m["player_a"])
            name_b = self.store.member_name(m["player_b"])
            if m["score_a"] > m["score_b"]:
                winner = name_a
            elif m["score_b"] > m["score_a"]:
                winner = name_b
            else:
                winner = "Draw"
            tag = "even" if idx % 2 == 0 else "odd"
            self.match_table.insert(
                "",
                "end",
                iid=str(m["id"]),
                values=(m["id"], m["date"], m["sport"], name_a, f"{m['score_a']} - {m['score_b']}", name_b, winner),
                tags=(tag,),
            )
            idx += 1

    def refresh(self):
        member_opts = [f"{m['id']} - {m['name']}" for m in self.store.data["members"]]
        set_choices(self.pa_box, member_opts)
        if len(member_opts) > 1 and self.pb_box.get() not in member_opts:
            self.pb_box["values"] = member_opts
            self.pb_box.set(member_opts[1])
        else:
            set_choices(self.pb_box, member_opts)
        self.refresh_leaderboard()
        self.refresh_matches()