"""
Module 4: Player Rankings & Ratings Module
Description:
    Logs casual match results (Badminton and Tennis) and computes internal
    Elo ratings, win/loss records, and leaderboard standings with full CRUD,
    real-time search, sortable match history, date range filter and CSV leaderboard export.
"""
import calendar
import csv
import tkinter as tk
import tkinter.font as tkfont
from datetime import date, timedelta
from tkinter import filedialog, messagebox, ttk

from Utils import (
    BG_MAIN,
    BORDER_GREY,
    BORDER_LIGHT,
    CARD_WHITE,
    DANGER_BG,
    DANGER_HOVER,
    DANGER_TEXT,
    FONT_BODY,
    FONT_BOLD,
    FONT_KPI,
    FONT_SMALL,
    FONT_SUBTITLE,
    FONT_TITLE,
    SKY_DARK,
    SKY_PRIMARY,
    SKY_SOFT,
    TEXT_MAIN,
    TEXT_MUTED,
    Tab,
    make_table,
    normalize_sport,
    parse_id,
    set_choices,
)

SPORTS = ("Badminton", "Tennis")
START_RATING = 1000
K_FACTOR = 32

MATCH_COLUMNS = ("ID", "Date", "Sport", "Player A", "Score", "Player B", "Winner")
PRESETS = ("All time", "Today", "Last 7 days", "This month")

RULE_HINTS = {
    "Badminton": "First to 21  •  win by 2 after 20-20  •  capped at 30-29",
    "Tennis": "First to 11  •  win by 2 after 10-10  •  capped at 21",
}

CHIP_OFF = "#E2E8F0"        # inactive chip / secondary button
PLACEHOLDER = "#94A3B8"


# ---------------------------------------------------------------- scoring rules
def check_score(sport, s1, s2):
    """Return an error message if the score is not a legal final score, otherwise None."""
    sport = normalize_sport(sport)
    if sport not in SPORTS:
        return "Unsupported sport selected."

    if s1 < 0 or s2 < 0:
        return "Scores cannot be negative."

    if s1 == s2:
        return "Scores cannot be tied. One player must win the match."

    high = max(s1, s2)
    low = min(s1, s2)

    if sport == "Badminton":
        # 21 points (opponent 0-19), or win by 2 after 20-20, capped at 30-29
        ok = (high == 21 and low <= 19) \
            or (22 <= high <= 29 and high - low == 2) \
            or (high == 30 and low == 29)
        if not ok:
            return ("Invalid Badminton score.\n\n"
                    "- A game is won at 21 points (opponent has 0 to 19).\n"
                    "- If it reaches 20-20, a player must lead by 2 (22-20, 23-21 ... 29-27).\n"
                    "- The game ends at 30-29.")
    elif sport == "Tennis":
        # 11 points (opponent 0-9), or win by 2 after 10-10, capped at 21 (21-19 / 21-20)
        ok = (high == 11 and low <= 9) \
            or (12 <= high <= 20 and high - low == 2) \
            or (high == 21 and low in (19, 20))
        if not ok:
            return ("Invalid Tennis score.\n\n"
                    "- A game is won at 11 points (opponent has 0 to 9).\n"
                    "- If it reaches 10-10, a player must lead by 2 (12-10, 13-11 ... 20-18).\n"
                    "- The game ends at 21 points (21-19 or 21-20).")
    return None


def is_int(value):
    """True for whole numbers stored as int (True/False are not accepted)."""
    return isinstance(value, int) and not isinstance(value, bool)


def valid_date_text(text):
    """True if text is a real date written as YYYY-MM-DD."""
    if not isinstance(text, str):
        return False
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def match_problem(m):
    """Return a short reason if a stored match record cannot be used, or None if it is valid."""
    if not isinstance(m, dict):
        return "data"
    for key in ("id", "sport", "date", "player_a", "player_b", "score_a", "score_b"):
        if m.get(key) is None:
            return "data"
    sport = normalize_sport(m["sport"])
    if sport not in SPORTS:
        return "sport"
    for key in ("id", "player_a", "player_b", "score_a", "score_b"):
        if not is_int(m[key]):
            return "data"
    if not valid_date_text(m["date"]):
        return "date"
    if m["player_a"] == m["player_b"]:
        return "same player"
    if check_score(sport, m["score_a"], m["score_b"]) is not None:
        return "score"
    return None


def record_date(m):
    """Date text of a match record ('' if it is missing or not text)."""
    day = m.get("date")
    return day if isinstance(day, str) else ""


def record_id(m):
    """Numeric ID of a match record (0 if it is missing or not a whole number)."""
    mid = m.get("id")
    return mid if is_int(mid) else 0


def cell_text(value):
    """Text for a form field or table cell ('' for missing values)."""
    return "" if value is None else str(value)


def safe_csv_text(value):
    """Stop spreadsheet programs from treating text such as =HYPERLINK(...) as a formula."""
    text = str(value)

    if text.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + text

    return text


# ---------------------------------------------------------------- small UI building blocks
def pill_points(width, height):
    """Corner points of a rounded rectangle (fully rounded ends) for a smooth canvas polygon."""
    r = height / 2
    x1, y1, x2, y2 = 1, 1, width - 1, height - 1
    return [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y1 + r,
            x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]


class PillButton(tk.Canvas):
    """Rounded flat button drawn on a canvas. Used for every button in this tab."""

    def __init__(self, parent, text, command=None, *, fill, color, hover, parent_bg,
                 outline="", font=FONT_BOLD, padx=18, pady=8, cursor="hand2"):
        self._font = tkfont.Font(font=font)
        self._padx = padx
        self._height = self._font.metrics("linespace") + 2 * pady
        super().__init__(parent, width=10, height=self._height, bg=parent_bg,
                         highlightthickness=0, bd=0, cursor=cursor)
        self.command = command
        self.look = {"fill": fill, "color": color, "hover": hover, "outline": outline}
        self.shape = self.create_polygon(0, 0, 0, 0, 0, 0, smooth=True, fill=fill, outline=outline, width=1)
        self.label = self.create_text(0, 0, text=text, fill=color, font=font)
        self.set_text(text)
        self.bind("<Enter>", lambda _e: self.itemconfigure(self.shape, fill=self.look["hover"]))
        self.bind("<Leave>", lambda _e: self.itemconfigure(self.shape, fill=self.look["fill"]))
        self.bind("<Button-1>", self.on_click)

    def set_text(self, text):
        width = self._font.measure(text) + 2 * self._padx
        self.configure(width=width)
        self.coords(self.shape, *pill_points(width, self._height))
        self.coords(self.label, width / 2, self._height / 2)
        self.itemconfigure(self.label, text=text)

    def restyle(self, fill, color, hover, outline=""):
        self.look = {"fill": fill, "color": color, "hover": hover, "outline": outline}
        self.itemconfigure(self.shape, fill=fill, outline=outline)
        self.itemconfigure(self.label, fill=color)

    def on_click(self, _event=None):
        if self.command is not None:
            self.command()


class ChipGroup(tk.Frame):
    """A row of pill-shaped choices. The chosen one is highlighted (like a segmented control)."""

    def __init__(self, parent, options, variable, command=None, *, parent_bg=CARD_WHITE, padx=16, pady=6):
        super().__init__(parent, bg=parent_bg)
        self.variable = variable
        self.command = command
        self.chips = {}
        for option in options:
            chip = PillButton(self, option, lambda o=option: self.choose(o), fill=CHIP_OFF, color="#475569",
                              hover=SKY_SOFT, parent_bg=parent_bg, padx=padx, pady=pady)
            chip.pack(side="left", padx=(0, 6))
            self.chips[option] = chip
        variable.trace_add("write", lambda *_a: self.render())
        self.render()

    def choose(self, option):
        self.variable.set(option)
        if self.command is not None:
            self.command(option)

    def render(self):
        current = self.variable.get()
        for option, chip in self.chips.items():
            if option == current:
                chip.restyle(SKY_PRIMARY, "white", SKY_DARK)
            else:
                chip.restyle(CHIP_OFF, "#475569", SKY_SOFT)


class SearchBox(tk.Frame):
    """Search field with a magnifier icon, grey placeholder text and a clear (x) button."""

    def __init__(self, parent, variable, placeholder, width=22):
        super().__init__(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1)
        self.variable = variable

        icon = tk.Canvas(self, width=18, height=18, bg=CARD_WHITE, highlightthickness=0)
        icon.create_oval(3, 3, 12, 12, outline=TEXT_MUTED, width=2)
        icon.create_line(11, 11, 16, 16, fill=TEXT_MUTED, width=2)
        icon.pack(side="left", padx=(10, 4), pady=8)

        self.entry = tk.Entry(self, textvariable=variable, relief="flat", bd=0, width=width, font=FONT_BODY,
                              bg=CARD_WHITE, fg=TEXT_MAIN, insertbackground=TEXT_MAIN, highlightthickness=0)
        self.entry.pack(side="left", fill="x", expand=True, pady=8)

        self.clear = tk.Label(self, text="×", bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 13), cursor="hand2")
        self.clear.bind("<Button-1>", lambda _e: variable.set(""))

        self.hint = tk.Label(self, text=placeholder, bg=CARD_WHITE, fg=PLACEHOLDER, font=FONT_BODY)
        self.hint.bind("<Button-1>", lambda _e: self.entry.focus_set())

        self.entry.bind("<FocusIn>", lambda _e: self.configure(highlightbackground=SKY_PRIMARY))
        self.entry.bind("<FocusOut>", lambda _e: self.configure(highlightbackground=BORDER_GREY))
        variable.trace_add("write", lambda *_a: self.sync())
        self.sync()

    def sync(self):
        if self.variable.get() == "":
            self.hint.place(in_=self.entry, x=2, rely=0.5, anchor="w")
            self.clear.pack_forget()
        else:
            self.hint.place_forget()
            self.clear.pack(side="right", padx=(0, 10))


class ScoreBox(tk.Frame):
    """Large centred score entry."""

    def __init__(self, parent, variable):
        super().__init__(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1)
        self.entry = tk.Entry(self, textvariable=variable, width=4, justify="center", font=("Segoe UI", 16, "bold"),
                              relief="flat", bd=0, bg=CARD_WHITE, fg=TEXT_MAIN, insertbackground=TEXT_MAIN,
                              highlightthickness=0)
        self.entry.pack(padx=8, pady=6)
        self.entry.bind("<FocusIn>", lambda _e: self.configure(highlightbackground=SKY_PRIMARY))
        self.entry.bind("<FocusOut>", lambda _e: self.configure(highlightbackground=BORDER_GREY))


class DateField(tk.Frame):
    """Clickable date box with a calendar icon. Opens the calendar when clicked."""

    def __init__(self, parent, variable, command, caption="", placeholder="Any date", on_clear=None):
        super().__init__(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1, cursor="hand2")
        self.variable = variable
        self.placeholder = placeholder
        self.on_clear = on_clear

        icon = tk.Canvas(self, width=18, height=18, bg=CARD_WHITE, highlightthickness=0, cursor="hand2")
        icon.create_rectangle(2, 4, 16, 16, outline=SKY_PRIMARY, width=2)
        icon.create_line(2, 8, 16, 8, fill=SKY_PRIMARY, width=2)
        icon.create_line(6, 2, 6, 5, fill=SKY_PRIMARY, width=2)
        icon.create_line(12, 2, 12, 5, fill=SKY_PRIMARY, width=2)
        icon.pack(side="left", padx=(10, 6), pady=8)

        parts = [icon]
        if caption != "":
            cap = tk.Label(self, text=caption, bg=CARD_WHITE, fg=TEXT_MUTED, font=FONT_SMALL, cursor="hand2")
            cap.pack(side="left", padx=(0, 6))
            parts.append(cap)

        self.value = tk.Label(self, text="", bg=CARD_WHITE, font=FONT_BOLD, width=10, anchor="w", cursor="hand2")
        self.value.pack(side="left", padx=(0, 8))
        parts.append(self.value)

        self.clear = tk.Label(self, text="×", bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 13), cursor="hand2")
        self.clear.bind("<Button-1>", lambda _e: self.on_clear())

        for part in [self] + parts:
            part.bind("<Button-1>", lambda _e: command())
        variable.trace_add("write", lambda *_a: self.sync())
        self.sync()

    def sync(self):
        text = self.variable.get()
        if text == "":
            self.value.configure(text=self.placeholder, fg=PLACEHOLDER, font=FONT_BODY)
            self.clear.pack_forget()
        else:
            self.value.configure(text=text, fg=TEXT_MAIN, font=FONT_BOLD)
            if self.on_clear is not None:
                self.clear.pack(side="right", padx=(0, 10))


class StatCard(tk.Frame):
    """Small summary card: title, big value and a muted sub line."""

    def __init__(self, parent, title, accent):
        super().__init__(parent, bg=CARD_WHITE, highlightbackground=BORDER_LIGHT, highlightthickness=1)
        tk.Frame(self, bg=accent, width=4).pack(side="left", fill="y")
        body = tk.Frame(self, bg=CARD_WHITE)
        body.pack(side="left", fill="both", expand=True, padx=16, pady=12)
        tk.Label(body, text=title.upper(), font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED, bg=CARD_WHITE).pack(anchor="w")
        self.value = tk.Label(body, text="-", font=FONT_KPI, fg=TEXT_MAIN, bg=CARD_WHITE)
        self.value.pack(anchor="w", pady=(2, 0))
        self.sub = tk.Label(body, text="", font=FONT_SMALL, fg=TEXT_MUTED, bg=CARD_WHITE)
        self.sub.pack(anchor="w")

    def set(self, value, sub=""):
        self.value.configure(text=value)
        self.sub.configure(text=sub)


class EmptyNotice:
    """Friendly message shown on top of a table when it has no rows."""

    def __init__(self, table):
        self.label = tk.Label(table, text="", font=FONT_BODY, fg=TEXT_MUTED, bg=CARD_WHITE)

    def show(self, text):
        self.label.configure(text=text)
        self.label.place(relx=0.5, rely=0.62, anchor="center")

    def hide(self):
        self.label.place_forget()


def make_card(parent, title):
    """White rounded-look card with a title row. Returns (card, header_row, title_label, body)."""
    card = tk.Frame(parent, bg=CARD_WHITE, highlightbackground=BORDER_LIGHT, highlightthickness=1)
    head = tk.Frame(card, bg=CARD_WHITE)
    head.pack(fill="x", padx=20, pady=(16, 12))
    title_label = tk.Label(head, text=title, font=FONT_SUBTITLE, fg=TEXT_MAIN, bg=CARD_WHITE)
    title_label.pack(side="left")
    body = tk.Frame(card, bg=CARD_WHITE)
    body.pack(fill="x", padx=20, pady=(0, 18))
    return card, head, title_label, body


def shorten(text, limit):
    if len(text) <= limit:
        return text
    return text[:limit - 1] + "…"


def format_table(table, left_columns):
    """Align headings with their data, and share any extra width equally between all columns."""
    table.column("#0", width=0, stretch=False)
    for col in table["columns"]:
        anchor = "w" if col in left_columns else "center"
        table.heading(col, text=col.upper(), anchor=anchor)
        table.column(col, anchor=anchor, stretch=True)


# ---------------------------------------------------------------- date picker
def open_calendar(root, target_var, today_str, on_select):
    """Pop-up calendar. Writes the chosen date (YYYY-MM-DD) into target_var, then calls on_select()."""
    top = tk.Toplevel(root)
    top.title("Select Date")
    top.configure(bg=CARD_WHITE, padx=18, pady=16)
    top.resizable(False, False)
    top.transient(root)
    top.grab_set()

    # the variable may be empty (date filter), so start from today in that case
    try:
        cur = date.fromisoformat(target_var.get())
    except ValueError:
        cur = date.fromisoformat(today_str)
    state = {"y": cur.year, "m": cur.month}

    header = tk.Frame(top, bg=CARD_WHITE)
    header.pack(fill="x", pady=(0, 10))
    month_lbl = tk.Label(header, text="", bg=CARD_WHITE, fg=TEXT_MAIN, font=FONT_SUBTITLE)
    PillButton(header, "‹", lambda: shift(-1), fill="#F1F5F9", color=TEXT_MAIN, hover=CHIP_OFF,
               parent_bg=CARD_WHITE, padx=12, pady=3).pack(side="left")
    month_lbl.pack(side="left", expand=True)
    PillButton(header, "›", lambda: shift(1), fill="#F1F5F9", color=TEXT_MAIN, hover=CHIP_OFF,
               parent_bg=CARD_WHITE, padx=12, pady=3).pack(side="right")

    cal_frame = tk.Frame(top, bg=CARD_WHITE)
    cal_frame.pack()

    def pick_day(d_str):
        target_var.set(d_str)
        top.destroy()
        on_select()

    def render():
        for widget in cal_frame.winfo_children():
            widget.destroy()
        month_lbl.config(text=f"{calendar.month_name[state['m']]} {state['y']}")

        for col, name in enumerate(["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]):
            tk.Label(cal_frame, text=name, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold"),
                     width=4).grid(row=0, column=col, pady=(0, 6))

        for row, week in enumerate(calendar.monthcalendar(state["y"], state["m"]), start=1):
            for col, day in enumerate(week):
                if day == 0:
                    continue
                d_str = f"{state['y']}-{state['m']:02d}-{day:02d}"
                selected = d_str == target_var.get()
                is_today = d_str == today_str
                is_future = d_str > today_str

                if selected:
                    bg, fg = SKY_PRIMARY, "white"
                elif is_today:
                    bg, fg = SKY_SOFT, SKY_DARK
                else:
                    bg, fg = CARD_WHITE, TEXT_MAIN

                tk.Button(
                    cal_frame, text=str(day), width=3, relief="flat", bd=0, bg=bg, fg=fg,
                    activebackground=SKY_SOFT, activeforeground=SKY_DARK, disabledforeground="#CBD5E1",
                    font=("Segoe UI", 10, "bold" if (selected or is_today) else "normal"),
                    cursor="arrow" if is_future else "hand2",
                    state="disabled" if is_future else "normal",
                    command=lambda d=d_str: pick_day(d)
                ).grid(row=row, column=col, padx=1, pady=1)

    def shift(delta):
        month = state["m"] + delta
        if month == 0:
            state["y"], state["m"] = state["y"] - 1, 12
        elif month == 13:
            state["y"], state["m"] = state["y"] + 1, 1
        else:
            state["m"] = month
        render()

    footer = tk.Frame(top, bg=CARD_WHITE)
    footer.pack(fill="x", pady=(12, 0))
    PillButton(footer, "Today", lambda: pick_day(today_str), fill=SKY_SOFT, color=SKY_DARK, hover="#BAE6FD",
               parent_bg=CARD_WHITE, padx=16, pady=5).pack(side="left")
    render()

    # open next to the mouse pointer
    top.update_idletasks()
    w, h = top.winfo_reqwidth(), top.winfo_reqheight()
    x = min(max(0, root.winfo_pointerx() - w // 2), max(0, root.winfo_screenwidth() - w))
    y = min(max(0, root.winfo_pointery() + 14), max(0, root.winfo_screenheight() - h - 60))
    top.geometry(f"+{x}+{y}")


class CellTooltip:
    """Shows the full text of a table cell after the mouse rests on it for a moment."""

    DELAY = 600   # milliseconds

    def __init__(self, table):
        self.table = table
        self.job = None
        self.window = None
        self.last_cell = None
        table.bind("<Motion>", self.on_motion, add="+")
        table.bind("<Leave>", self.on_leave, add="+")
        table.bind("<ButtonPress>", self.on_leave, add="+")
        table.bind("<MouseWheel>", self.on_leave, add="+")

    def cancel(self):
        if self.job is not None:
            self.table.after_cancel(self.job)
            self.job = None
        if self.window is not None:
            self.window.destroy()
            self.window = None

    def on_leave(self, _event=None):
        self.cancel()
        self.last_cell = None

    def on_motion(self, event):
        row = self.table.identify_row(event.y)
        col = self.table.identify_column(event.x)
        if (row, col) == self.last_cell:
            return   # still inside the same cell
        self.cancel()
        self.last_cell = (row, col)
        if row == "" or self.table.identify_region(event.x, event.y) != "cell":
            return
        x, y = event.x_root, event.y_root
        self.job = self.table.after(self.DELAY, lambda: self.show(row, col, x, y))

    def show(self, row, col, x, y):
        self.job = None
        if not self.table.exists(row):
            return
        values = self.table.item(row, "values")
        index = int(col[1:]) - 1
        if index < 0 or index >= len(values):
            return
        text = str(values[index])
        if text == "":
            return

        self.window = tk.Toplevel(self.table)
        self.window.overrideredirect(True)
        try:
            self.window.attributes("-topmost", True)
        except tk.TclError:
            pass
        tk.Label(self.window, text=text, bg="#0F172A", fg="#F8FAFC", font=("Segoe UI", 9),
                 padx=8, pady=4, wraplength=420, justify="left").pack()
        self.window.geometry(f"+{x + 14}+{y + 18}")


class RankingTab(Tab):
    """Casual Game Logger & Internal Leaderboard Ratings tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__editing_match_id = None
        self.editing_item = None     # the exact match record being edited
        self.row_match = {}          # table row id -> match record shown in that row
        self.warned = set()          # data warnings that were already shown once
        self.sport_var = tk.StringVar(value="Badminton")
        self.player_a_var = tk.StringVar()
        self.player_b_var = tk.StringVar()
        self.score_a_var = tk.StringVar()
        self.score_b_var = tk.StringVar()
        self.match_date = tk.StringVar(value=store.today)
        self.board_sport_var = tk.StringVar(value="Badminton")
        self.search_player_var = tk.StringVar()   # leaderboard search
        self.search_match_var = tk.StringVar()    # match history search
        self.from_date = tk.StringVar(value="")   # match history filter (empty = no limit)
        self.to_date = tk.StringVar(value="")
        self.preset_var = tk.StringVar(value="All time")   # which quick date chip is active

        # sorting of match history: None = default (newest date first)
        self.sort_col = None
        self.sort_desc = False

        super().__init__(notebook, store, on_refresh, title="  Player Rankings")
        self.migrate_legacy_sports()
        self.build_ui()
        # Take an initial snapshot as soon as the Ranking tab is constructed,
        # before a member can later be deleted from the Membership tab.
        self.sync_member_archive()

    @property
    def editing_match_id(self):
        """Return currently edited match ID, or None in create mode."""
        return self.__editing_match_id

    @editing_match_id.setter
    def editing_match_id(self, value):
        self.__editing_match_id = value
        if value is None:
            self.editing_item = None
        if hasattr(self, "save_btn"):
            if value is None:
                self.save_btn.set_text("Record Match")
                self.form_title.configure(text="Match Details", fg=TEXT_MAIN)
            else:
                self.save_btn.set_text(f"Update #{value}")
                self.form_title.configure(text=f"Editing Match #{value}", fg=SKY_PRIMARY)

    # ------------------------------------------------------------ UI
    def build_ui(self):
        """Construct the Player Rankings & Match Logger UI."""
        self.setup_styles()
        self.build_header()
        self.build_stats()
        self.build_leaderboard()
        self.build_form()
        self.build_history()

        # click a column heading to sort
        self.update_headings()

        # real-time search: update the tables every time the text changes
        self.search_player_var.trace_add("write", lambda *_a: self.refresh_leaderboard())
        self.search_match_var.trace_add("write", lambda *_a: self.refresh_matches())
        self.from_date.trace_add("write", lambda *_a: self.sync_preset())
        self.to_date.trace_add("write", lambda *_a: self.sync_preset())
        self.sport_var.trace_add("write", lambda *_a: self.update_rule_hint())
        self.update_rule_hint()

    def setup_styles(self):
        style = ttk.Style(self.frame)
        style.configure("Rank.Treeview", background=CARD_WHITE, fieldbackground=CARD_WHITE, foreground=TEXT_MAIN,
                        font=FONT_BODY, rowheight=40, borderwidth=0,
                        bordercolor=CARD_WHITE, lightcolor=CARD_WHITE, darkcolor=CARD_WHITE)
        style.map("Rank.Treeview", background=[("selected", SKY_SOFT)], foreground=[("selected", SKY_DARK)])
        style.configure("Rank.Treeview.Heading", background=CARD_WHITE, foreground=TEXT_MUTED,
                        font=("Segoe UI", 8, "bold"), padding=[10, 10], borderwidth=0, relief="flat",
                        bordercolor=CARD_WHITE, lightcolor=CARD_WHITE, darkcolor=CARD_WHITE)
        style.map("Rank.Treeview.Heading", background=[("active", "#F8FAFC")])

    def style_table(self, table):
        table.configure(style="Rank.Treeview")
        table.master.configure(highlightbackground=BORDER_LIGHT, highlightcolor=BORDER_LIGHT)
        table.tag_configure("gold", background="#FEF3C7")
        table.tag_configure("silver", background="#E2E8F0")
        table.tag_configure("bronze", background="#FFEDD5")

    def build_header(self):
        header = tk.Frame(self.frame, bg=BG_MAIN)
        header.pack(fill="x", pady=(0, 14))
        left = tk.Frame(header, bg=BG_MAIN)
        left.pack(side="left")
        tk.Label(left, text="Player Rankings & Casual Match Logs", font=FONT_TITLE, fg=TEXT_MAIN, bg=BG_MAIN).pack(anchor="w")
        tk.Label(left, text="Log a result and the Elo leaderboard updates instantly.", font=FONT_BODY,
                 fg=TEXT_MUTED, bg=BG_MAIN).pack(anchor="w", pady=(2, 0))
        PillButton(header, "Elo rating  •  K-factor 32  •  No draws", None, fill=SKY_SOFT, color=SKY_DARK,
                   hover=SKY_SOFT, parent_bg=BG_MAIN, padx=16, pady=6, cursor="arrow").pack(side="right")

    def build_stats(self):
        row = tk.Frame(self.frame, bg=BG_MAIN)
        row.pack(fill="x", pady=(0, 14))
        self.stat_matches = StatCard(row, "Matches played", SKY_PRIMARY)
        self.stat_players = StatCard(row, "Active players", "#10B981")
        self.stat_top = StatCard(row, "Top rated", "#F59E0B")
        self.stat_latest = StatCard(row, "Latest match", "#8B5CF6")
        for col, card in enumerate((self.stat_matches, self.stat_players, self.stat_top, self.stat_latest)):
            row.columnconfigure(col, weight=1, uniform="stats")
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 7, 0 if col == 3 else 7))

    def build_form(self):
        card, head, self.form_title, form = make_card(self.frame, "Match Details")
        card.pack(fill="x", pady=(0, 14))
        ChipGroup(head, SPORTS, self.sport_var).pack(side="right")

        def caption(text, col):
            tk.Label(form, text=text.upper(), font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED,
                     bg=CARD_WHITE).grid(row=0, column=col, sticky="w", padx=6, pady=(0, 6))

        caption("Player A", 0)
        self.pa_box = ttk.Combobox(form, textvariable=self.player_a_var, state="readonly", width=22)
        self.pa_box.grid(row=1, column=0, padx=6, sticky="w")

        caption("Score A", 1)
        ScoreBox(form, self.score_a_var).grid(row=1, column=1, padx=6)

        tk.Label(form, text="VS", font=("Segoe UI", 10, "bold"), fg=PLACEHOLDER, bg=CARD_WHITE).grid(row=1, column=2, padx=8)

        caption("Score B", 3)
        ScoreBox(form, self.score_b_var).grid(row=1, column=3, padx=6)

        caption("Player B", 4)
        self.pb_box = ttk.Combobox(form, textvariable=self.player_b_var, state="readonly", width=22)
        self.pb_box.grid(row=1, column=4, padx=6, sticky="w")

        caption("Date", 5)
        DateField(form, self.match_date, self.pick_match_date).grid(row=1, column=5, padx=(24, 6), sticky="w")

        actions = tk.Frame(form, bg=CARD_WHITE)
        actions.grid(row=2, column=0, columnspan=6, sticky="we", pady=(16, 0))
        self.save_btn = PillButton(actions, "Record Match", self.save_match, fill=SKY_PRIMARY, color="white",
                                   hover=SKY_DARK, parent_bg=CARD_WHITE, padx=26, pady=10)
        self.save_btn.pack(side="left", padx=(6, 8))
        PillButton(actions, "Reset", self.reset_form, fill=CHIP_OFF, color="#334155", hover="#CBD5E1",
                   parent_bg=CARD_WHITE, padx=22, pady=10).pack(side="left")
        self.rule_hint = tk.Label(actions, text="", font=FONT_SMALL, fg=TEXT_MUTED, bg=CARD_WHITE)
        self.rule_hint.pack(side="left", padx=18)

    def build_leaderboard(self):
        card, head, _title, body = make_card(self.frame, "Leaderboard")
        card.pack(fill="x", pady=(0, 14))
        ChipGroup(head, SPORTS, self.board_sport_var, lambda _o: self.refresh_leaderboard()).pack(side="left", padx=(18, 0))
        PillButton(head, "Export CSV", self.export_leaderboard_csv, fill=CHIP_OFF, color="#334155", hover="#CBD5E1",
                   parent_bg=CARD_WHITE, padx=18, pady=8).pack(side="right")
        SearchBox(head, self.search_player_var, "Search player…", width=20).pack(side="right", padx=(0, 10))

        self.board_table = make_table(
            body,
            ("Rank", "Player", "Matches", "Wins", "Losses", "Win %", "Rating"),
            5,
            [70, 230, 100, 90, 90, 100, 120],
        )
        self.style_table(self.board_table)
        format_table(self.board_table, left_columns=("Player",))
        self.board_tip = CellTooltip(self.board_table)
        self.board_empty = EmptyNotice(self.board_table)

    def build_history(self):
        card, head, _title, body = make_card(self.frame, "Match History")
        card.pack(fill="x", pady=(0, 6))
        PillButton(head, "Delete", self.delete_match, fill=DANGER_BG, color=DANGER_TEXT, hover=DANGER_HOVER,
                   parent_bg=CARD_WHITE, padx=18, pady=8).pack(side="right")
        PillButton(head, "Edit", self.edit_match, fill=SKY_SOFT, color=SKY_DARK, hover="#BAE6FD",
                   parent_bg=CARD_WHITE, padx=18, pady=8).pack(side="right", padx=(0, 8))
        SearchBox(head, self.search_match_var, "Search name, sport, date or ID…", width=28).pack(side="right", padx=(0, 10))

        # date range filter: From -> To, plus quick presets
        filters = tk.Frame(body, bg=CARD_WHITE)
        filters.pack(fill="x", pady=(0, 14))
        tk.Label(filters, text="DATE RANGE", font=("Segoe UI", 8, "bold"), fg=TEXT_MUTED,
                 bg=CARD_WHITE).pack(side="left", padx=(0, 12))
        DateField(filters, self.from_date, lambda: self.pick_filter_date(self.from_date), caption="From",
                  on_clear=lambda: self.clear_one_date(self.from_date)).pack(side="left")
        tk.Label(filters, text="→", font=("Segoe UI", 12), fg=PLACEHOLDER, bg=CARD_WHITE).pack(side="left", padx=10)
        DateField(filters, self.to_date, lambda: self.pick_filter_date(self.to_date), caption="To",
                  on_clear=lambda: self.clear_one_date(self.to_date)).pack(side="left")
        tk.Frame(filters, bg=BORDER_LIGHT, width=1).pack(side="left", fill="y", padx=18, pady=4)
        ChipGroup(filters, PRESETS, self.preset_var, self.apply_preset, padx=14, pady=5).pack(side="left")

        self.match_table = make_table(
            body,
            MATCH_COLUMNS,
            5,
            [60, 110, 110, 180, 95, 180, 160],
        )
        self.style_table(self.match_table)
        format_table(self.match_table, left_columns=("Player A", "Player B", "Winner"))
        self.match_tip = CellTooltip(self.match_table)
        self.match_empty = EmptyNotice(self.match_table)

    def update_rule_hint(self):
        self.rule_hint.configure(text=RULE_HINTS.get(self.sport_var.get(), ""))

    # ------------------------------------------------------------ helpers
    def migrate_legacy_sports(self):
        """Rewrite legacy match sport labels so saved records use the current name."""
        changed = False
        for match in self.store.data["matches"]:
            if isinstance(match, dict):
                sport = normalize_sport(match.get("sport"))
                if sport != match.get("sport"):
                    match["sport"] = sport
                    changed = True
        if changed:
            self.store.save()

    def find_match(self, match_id):
        for m in self.store.data["matches"]:
            if isinstance(m, dict) and m.get("id") == match_id:
                return m
        return None

    def archived_member_records(self):
        """Read Ranking Module's private historical name cache, not the active member list."""
        records = self.store.data.get("ranking_member_archive", {})
        result = []

        # The archive is a dictionary because JSON object keys are strings.
        if isinstance(records, dict):
            for member_id, name in records.items():
                try:
                    numeric_id = int(member_id)
                except (TypeError, ValueError):
                    continue
                if is_int(numeric_id) and isinstance(name, str) and name.strip():
                    result.append({"id": numeric_id, "name": name})

        return result

    def sync_member_archive(self, save=True):
        """Snapshot active member names inside Ranking's own JSON data key."""
        archive = self.store.data.setdefault("ranking_member_archive", {})
        if not isinstance(archive, dict):
            archive = {}
            self.store.data["ranking_member_archive"] = archive

        changed = False
        for member in self.member_records():
            key = str(member["id"])
            name = str(member["name"])
            if archive.get(key) != name:
                archive[key] = name
                changed = True

        if changed and save and hasattr(self.store, "save"):
            self.store.save()
        return changed

    def member_display_name(self, member_id):
        """Resolve an ID from active members first, then the deleted-member archive."""
        for m in self.member_records():
            if m["id"] == member_id:
                return str(m["name"])

        for m in self.archived_member_records():
            if m["id"] == member_id:
                return str(m["name"])

        return f"Unknown (ID: {member_id})"

    def match_player_name(self, match, side):
        """Use the name saved with the match; fall back to active/archive records for old data."""
        saved_name = match.get(f"{side}_name")
        if isinstance(saved_name, str) and saved_name.strip():
            return saved_name
        return self.member_display_name(match.get(side))

    def backfill_match_names(self):
        """Cache active names and attach name snapshots to older match records."""
        changed = self.sync_member_archive(save=False)
        for match in self.store.data["matches"]:
            if not isinstance(match, dict):
                continue

            for side in ("player_a", "player_b"):
                name_key = f"{side}_name"
                saved_name = match.get(name_key)
                if isinstance(saved_name, str) and saved_name.strip():
                    continue

                member_id = match.get(side)
                if not is_int(member_id):
                    continue

                resolved_name = self.member_display_name(member_id)
                if not resolved_name.startswith("Unknown (ID:"):
                    match[name_key] = resolved_name
                    changed = True

        if changed and hasattr(self.store, "save"):
            self.store.save()

    def winner_name(self, m):
        problem = match_problem(m)
        if problem is not None:
            return f"Invalid ({problem})"
        if m["score_a"] > m["score_b"]:
            return self.match_player_name(m, "player_a")
        return self.match_player_name(m, "player_b")

    def visible_matches(self):
        """Only matches of the supported sports (other sports stay in the JSON, but are ignored)."""
        result = []
        for m in self.store.data["matches"]:
            if isinstance(m, dict) and normalize_sport(m.get("sport")) in SPORTS:
                result.append(m)
        return result

    def member_records(self):
        """Member records that have both an id and a name (broken member records are skipped)."""
        result = []
        for m in self.store.data["members"]:
            if isinstance(m, dict) and is_int(m.get("id")) and m.get("name") is not None:
                result.append(m)
        return result

    def valid_matches(self, sport):
        """Valid stored matches of one sport, oldest first. Invalid records never affect rankings."""
        sport = normalize_sport(sport)
        result = []
        for m in self.store.data["matches"]:
            if isinstance(m, dict) and normalize_sport(m.get("sport")) == sport and match_problem(m) is None:
                result.append(m)
        return sorted(result, key=lambda m: (m["date"], m["id"]))

    def duplicate_ids(self):
        """Match IDs that are used by more than one stored record."""
        seen = set()
        duplicates = set()
        for m in self.store.data["matches"]:
            if isinstance(m, dict) and is_int(m.get("id")):
                if m["id"] in seen:
                    duplicates.add(m["id"])
                seen.add(m["id"])
        return duplicates

    def unused_match_id(self):
        """Ask the shared store for a new ID, and skip any ID that is already used by a match."""
        used = set()
        for m in self.store.data["matches"]:
            if isinstance(m, dict) and is_int(m.get("id")):
                used.add(m["id"])
        mid = self.store.new_id()
        while mid in used:
            mid = self.store.new_id()
        return mid

    def match_for_row(self, row_id):
        """The exact match record shown in a table row (works even when IDs are duplicated)."""
        return self.row_match.get(row_id)

    def is_stored(self, item):
        for m in self.store.data["matches"]:
            if m is item:
                return True
        return False

    def remove_match(self, item):
        matches = self.store.data["matches"]
        for i in range(len(matches)):
            if matches[i] is item:
                del matches[i]
                return True
        return False

    def warn_once(self, key, message):
        if key not in self.warned:
            self.warned.add(key)
            self.show_warning(message)

    # ------------------------------------------------------------ match history sorting
    def match_sort_key(self, m, column):
        # every key ends with the match id so equal values keep a stable order
        if column == "ID":
            return (record_id(m),)
        if column == "Date":
            return (record_date(m), record_id(m))
        if column == "Sport":
            return (m["sport"].lower(), record_id(m))
        if column == "Player A":
            return (self.match_player_name(m, "player_a").lower(), record_id(m))
        if column == "Player B":
            return (self.match_player_name(m, "player_b").lower(), record_id(m))
        if column == "Winner":
            return (self.winner_name(m).lower(), record_id(m))
        # Score: total points of both sides
        total = 0
        if is_int(m.get("score_a")) and is_int(m.get("score_b")):
            total = m["score_a"] + m["score_b"]
        return (total, record_id(m))

    def get_sorted_matches(self):
        matches = self.visible_matches()
        if self.sort_col is None:
            # default: newest first
            return sorted(matches, key=lambda m: (record_date(m), record_id(m)), reverse=True)
        return sorted(matches, key=lambda m: self.match_sort_key(m, self.sort_col), reverse=self.sort_desc)

    def sort_by(self, column):
        if self.sort_col == column:
            self.sort_desc = not self.sort_desc   # same column again: flip direction
        else:
            self.sort_col = column
            self.sort_desc = False                # new column: ascending first
        self.update_headings()
        self.refresh_matches()

    def update_headings(self):
        for col in MATCH_COLUMNS:
            text = col.upper()
            if col == self.sort_col:
                text = text + (" ▼" if self.sort_desc else " ▲")
            self.match_table.heading(col, text=text, command=lambda c=col: self.sort_by(c))

    # ------------------------------------------------------------ date pickers and filter
    def pick_match_date(self):
        open_calendar(self.frame.winfo_toplevel(), self.match_date, self.store.today, lambda: None)

    def pick_filter_date(self, target_var):
        old = target_var.get()

        def done():
            start = self.from_date.get()
            end = self.to_date.get()
            if start != "" and end != "" and start > end:
                target_var.set(old)
                self.show_warning("The 'From' date cannot be later than the 'To' date.")
                return
            self.refresh_matches()

        open_calendar(self.frame.winfo_toplevel(), target_var, self.store.today, done)

    def clear_one_date(self, target_var):
        target_var.set("")
        self.refresh_matches()

    def preset_range(self, name):
        """Return (from, to) as text for a quick date chip. Empty text means no limit."""
        today = date.fromisoformat(self.store.today)
        if name == "Today":
            return (str(today), str(today))
        if name == "Last 7 days":
            return (str(today - timedelta(days=6)), str(today))
        if name == "This month":
            return (str(today.replace(day=1)), str(today))
        return ("", "")   # All time

    def apply_preset(self, name):
        start, end = self.preset_range(name)
        self.from_date.set(start)
        self.to_date.set(end)
        self.refresh_matches()

    def sync_preset(self):
        """Highlight the quick chip that matches the current From/To dates (or none)."""
        current = (self.from_date.get(), self.to_date.get())
        active = ""
        for name in PRESETS:
            if self.preset_range(name) == current:
                active = name
                break
        self.preset_var.set(active)

    # ------------------------------------------------------------ form actions
    def reset_form(self):
        self.editing_match_id = None
        self.score_a_var.set("")
        self.score_b_var.set("")
        self.match_date.set(self.store.today)

    def save_match(self):
        pa = parse_id(self.player_a_var.get())
        pb = parse_id(self.player_b_var.get())
        if pa == 0 or pb == 0:
            return self.show_warning("Please select two registered members.")

        # New matches must use active members. While editing an old match, keep its
        # existing archived opponent selectable without making that person active again.
        member_ids = {m["id"] for m in self.member_records()}
        editing_item = self.editing_item
        if editing_item is not None and self.is_stored(editing_item):
            if pa == editing_item.get("player_a"):
                member_ids.add(pa)
            if pb == editing_item.get("player_b"):
                member_ids.add(pb)

        # An archived participant may remain on the exact historical match being edited,
        # but cannot be selected for a new match or substituted into another match.
        original_item = self.editing_item if self.editing_item is not None and self.is_stored(self.editing_item) else None
        allowed_archived_ids = set()
        if original_item is not None:
            if pa == original_item.get("player_a"):
                allowed_archived_ids.add(pa)
            if pb == original_item.get("player_b"):
                allowed_archived_ids.add(pb)
        if (pa not in member_ids and pa not in allowed_archived_ids) or \
                (pb not in member_ids and pb not in allowed_archived_ids):
            return self.show_warning("One or both selected players do not exist.")
        if pa == pb:
            return self.show_warning("Player A and Player B must be different members.")

        try:
            sa = int(self.score_a_var.get().strip())
            sb = int(self.score_b_var.get().strip())
        except ValueError:
            return self.show_warning("Scores must be whole numbers.")
        if sa < 0 or sb < 0:
            return self.show_warning("Scores cannot be negative.")

        sport = self.sport_var.get()
        error = check_score(sport, sa, sb)
        if error is not None:
            return self.show_warning(error)

        day = self.match_date.get()
        if not valid_date_text(day):
            return self.show_warning("Please select a valid date.")
        if day > self.store.today:
            return self.show_warning("You cannot record a match in the future.")

        if self.editing_match_id is not None:
            mid = self.editing_match_id
            item = self.editing_item
            if item is None or not self.is_stored(item):
                item = self.find_match(mid)
            if item is None:
                return self.show_warning("Match no longer exists. Please refresh and try again.")
            # Keep the historical name if this side is an archived member;
            # otherwise refresh the snapshot from the active member record.
            name_a = self.member_display_name(pa)
            name_b = self.member_display_name(pb)
            if pa not in {m["id"] for m in self.member_records()} and pa == item.get("player_a"):
                name_a = self.match_player_name(item, "player_a")
            if pb not in {m["id"] for m in self.member_records()} and pb == item.get("player_b"):
                name_b = self.match_player_name(item, "player_b")

            item["sport"] = sport
            item["date"] = day
            item["player_a"] = pa
            item["player_b"] = pb
            item["player_a_name"] = name_a
            item["player_b_name"] = name_b
            item["score_a"] = sa
            item["score_b"] = sb
            self.reset_form()
            self.show_info("Match Updated", f"Match #{mid} updated.")
        else:
            mid = self.unused_match_id()
            self.store.data["matches"].append({
                "id": mid,
                "sport": sport,
                "date": day,
                "player_a": pa,
                "player_b": pb,
                "player_a_name": self.member_display_name(pa),
                "player_b_name": self.member_display_name(pb),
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
        item = self.match_for_row(sel[0])
        if item is None:
            return
        if not is_int(item.get("id")):
            return self.show_warning("This record has no valid ID, so it cannot be edited.")
        self.editing_match_id = item["id"]
        self.editing_item = item
        self.sport_var.set(item["sport"])
        self.pa_box.set(f"{item.get('player_a')} - {self.match_player_name(item, 'player_a')}")
        self.pb_box.set(f"{item.get('player_b')} - {self.match_player_name(item, 'player_b')}")
        self.score_a_var.set(cell_text(item.get("score_a")))
        self.score_b_var.set(cell_text(item.get("score_b")))
        self.match_date.set(record_date(item))

    def delete_match(self):
        sel = self.match_table.selection()
        if not sel:
            return self.show_warning("Select a match to delete.")
        item = self.match_for_row(sel[0])
        if item is None:
            return
        mid = item.get("id")
        if messagebox.askyesno("Delete Match", f"Remove match #{mid}? Rankings will be recalculated."):
            self.remove_match(item)
            if self.editing_item is item or (mid is not None and self.editing_match_id == mid):
                self.reset_form()
            # rankings, ratings and match counts are rebuilt from the match list on every refresh
            self.on_refresh()

    # ------------------------------------------------------------ Elo rating
    def _compute_rankings(self, sport):
        """
        Rebuild ratings using every valid historical participant, but return only
        current members for display. Deleted members remain hidden Elo opponents.
        """
        active_ids = set()
        stats = {}

        for m in self.member_records():
            active_ids.add(m["id"])
            stats[m["id"]] = {
                "name": str(m["name"]),
                "played": 0,
                "w": 0,
                "l": 0,
                "rating": float(START_RATING),
            }

        # Historical participants who are no longer active still take part in the
        # Elo calculation. Their results remain valid, but they are not displayed.
        matches = self.valid_matches(sport)
        for rec in matches:
            for side in ("player_a", "player_b"):
                player_id = rec[side]
                if player_id not in stats:
                    stats[player_id] = {
                        "name": self.match_player_name(rec, side),
                        "played": 0,
                        "w": 0,
                        "l": 0,
                        "rating": float(START_RATING),
                    }

        for rec in matches:
            pa, pb = rec["player_a"], rec["player_b"]
            sa, sb = rec["score_a"], rec["score_b"]

            if sa == sb:
                continue   # old tied match: no winner, so it is ignored

            a = stats[pa]
            b = stats[pb]

            # expected chance that player A wins
            expected_a = 1 / (1 + 10 ** ((b["rating"] - a["rating"]) / 400))

            if sa > sb:
                result_a = 1
                a["w"] += 1
                b["l"] += 1
            else:
                result_a = 0
                a["l"] += 1
                b["w"] += 1
            a["played"] += 1
            b["played"] += 1

            change = K_FACTOR * (result_a - expected_a)
            a["rating"] += change
            b["rating"] -= change

        # Deleted members are deliberately excluded from the visible leaderboard.
        visible_stats = [row for player_id, row in stats.items() if player_id in active_ids]
        return sorted(visible_stats, key=lambda x: (-round(x["rating"]), -x["w"], x["name"].lower()))

    # ------------------------------------------------------------ export
    def export_leaderboard_csv(self):
        """Export current leaderboard standings to a CSV file."""
        sport = self.board_sport_var.get()
        ranked = self._compute_rankings(sport)
        sport_tag = sport.lower().replace(" ", "_")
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
                writer.writerow(["Rank", "Player", "Matches", "Wins", "Losses", "Win %", "Rating"])
                for pos, row in enumerate(ranked, start=1):
                    win_percent = 0
                    if row["played"] > 0:
                        win_percent = row["w"] / row["played"] * 100
                    writer.writerow([pos, safe_csv_text(row["name"]), row["played"], row["w"], row["l"],
                                     f"{win_percent:.0f}%", round(row["rating"])])
            self.show_info("Exported", f"Leaderboard saved to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Failed to export leaderboard:\n{exc}")

    # ------------------------------------------------------------ show data
    def update_stats(self, sport, ranked):
        """Fill the four summary cards for the sport shown on the leaderboard."""
        played_matches = self.valid_matches(sport)

        self.stat_matches.set(str(len(played_matches)), sport)

        active = 0
        for row in ranked:
            if row["played"] > 0:
                active += 1
        self.stat_players.set(str(active), f"of {len(ranked)} members")

        if active > 0:
            best = ranked[0]
            self.stat_top.set(shorten(best["name"], 16), f"{best['rating']:.0f} pts")
        else:
            self.stat_top.set("-", "No matches yet")

        if played_matches:
            latest = sorted(played_matches, key=lambda m: (m["date"], m["id"]))[-1]
            days = (date.fromisoformat(self.store.today) - date.fromisoformat(latest["date"])).days
            if days <= 0:
                ago = "Today"
            elif days == 1:
                ago = "Yesterday"
            else:
                ago = f"{days} days ago"
            self.stat_latest.set(latest["date"], ago)
        else:
            self.stat_latest.set("-", "No matches yet")

    def refresh_leaderboard(self):
        self.clear_table(self.board_table)
        keyword = self.search_player_var.get().strip().lower()
        sport = self.board_sport_var.get()
        ranked = self._compute_rankings(sport)
        self.update_stats(sport, ranked)

        count = 0
        for idx, row in enumerate(ranked):
            if keyword != "" and keyword not in row["name"].lower():
                continue
            win_percent = 0
            if row["played"] > 0:
                win_percent = row["w"] / row["played"] * 100

            # top 3 players (who have played) get a gold / silver / bronze tint
            if row["played"] > 0 and idx == 0:
                tag = "gold"
            elif row["played"] > 0 and idx == 1:
                tag = "silver"
            elif row["played"] > 0 and idx == 2:
                tag = "bronze"
            else:
                tag = "even" if count % 2 == 0 else "odd"

            # idx + 1 is the real rank, even when the list is filtered
            self.board_table.insert(
                "",
                "end",
                values=(f"#{idx + 1}", row["name"], row["played"], row["w"], row["l"],
                        f"{win_percent:.0f}%", f"{row['rating']:.0f} pts"),
                tags=(tag,),
            )
            count += 1

        if count == 0:
            self.board_empty.show("No players match your search")
        else:
            self.board_empty.hide()

    def refresh_matches(self):
        self.clear_table(self.match_table)
        self.row_match = {}
        keyword = self.search_match_var.get().strip().lower()
        start = self.from_date.get()
        end = self.to_date.get()
        duplicates = self.duplicate_ids()

        count = 0
        for m in self.get_sorted_matches():
            day = record_date(m)
            if (start != "" or end != "") and not valid_date_text(day):
                continue   # a date filter is active, so records without a real date cannot match
            if start != "" and day < start:
                continue
            if end != "" and day > end:
                continue

            mid = m.get("id")
            name_a = self.match_player_name(m, "player_a")
            name_b = self.match_player_name(m, "player_b")
            if keyword == "" or keyword in name_a.lower() or keyword in name_b.lower() \
                    or keyword in m["sport"].lower() or keyword in day \
                    or keyword == str(mid):
                tag = "even" if count % 2 == 0 else "odd"

                shown_id = "" if mid is None else mid
                if is_int(mid) and mid in duplicates:
                    shown_id = f"{mid} (dup)"

                # every table row needs its own unique id, even when two records share a match ID
                base = "row" if mid is None else str(mid)
                row_id = base
                number = 2
                while row_id in self.row_match:
                    row_id = f"{base}#{number}"
                    number += 1
                self.row_match[row_id] = m

                score_a = "?" if m.get("score_a") is None else m.get("score_a")
                score_b = "?" if m.get("score_b") is None else m.get("score_b")
                self.match_table.insert(
                    "",
                    "end",
                    iid=row_id,
                    values=(shown_id, day, m["sport"], name_a,
                            f"{score_a} - {score_b}", name_b, self.winner_name(m)),
                    tags=(tag,),
                )
                count += 1

        if count == 0:
            if keyword != "" or start != "" or end != "":
                self.match_empty.show("No matches found for these filters")
            else:
                self.match_empty.show("No matches logged yet")
        else:
            self.match_empty.hide()

    # ------------------------------------------------------------ called by main.py
    def refresh(self):
        # Refresh this module's private name cache, then snapshot names on old matches.
        self.backfill_match_names()

        member_opts = []
        for m in self.member_records():
            member_opts.append(f"{m['id']} - {m['name']}")
        set_choices(self.pa_box, member_opts)
        set_choices(self.pb_box, member_opts)

        # no members at all: do not keep an old (deleted) player in the boxes
        if len(member_opts) == 0:
            self.pa_box.set("")
            self.pb_box.set("")

        # Player A and Player B should not start as the same person
        if self.pa_box.get() == self.pb_box.get() and len(member_opts) > 1:
            for option in member_opts:
                if option != self.pa_box.get():
                    self.pb_box.set(option)
                    break

        self.refresh_leaderboard()
        self.refresh_matches()

        duplicates = sorted(self.duplicate_ids())
        if duplicates:
            ids = ", ".join(str(d) for d in duplicates)
            self.warn_once("duplicate ids " + ids,
                           f"Duplicate match IDs found in the data: {ids}.\n"
                           "The affected rows are marked '(dup)' in the match history. "
                           "Please remove or fix the extra records.")
