from pathlib import Path
from tkinter import messagebox, ttk

# ---------------------------------------------------------------- Shared Settings

APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "sports_centre_data.json"
COACHING_FILE = APP_DIR / "coaching_data.txt"
REPORT_DIR = APP_DIR

PLANS = {
    "Annual": [600, 0.20, 365],
    "Monthly": [60, 0.10, 30],
    "Pay-As-You-Go": [0, 0, 0],
    "VIP": [1200, 0.25, 365],
    "Youth": [40, 0.15, 30],
    "Senior": [40, 0.15, 30],
    "Family": [150, 0.15, 365],
}

# Shared by the membership and ranking modules so both use the same sport list.
# A tuple is used because the list of sports does not change while the app runs.
SPORTS = ("Badminton", "Tennis", "Futsal", "Swimming", "Table Tennis")
START_RATING = 1000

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


def warn(message, parent=None):
    if parent is None:
        messagebox.showwarning("Check your input", message)
    else:
        messagebox.showwarning("Check your input", message, parent=parent)


def parse_id(text):
    return int(text.split(" - ")[0])


def set_choices(box, choices):
    box["values"] = choices
    if not choices:
        box.set("")
    elif box.get() not in choices:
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

    for col, width in zip(columns, widths):
        table.heading(col, text=col)
        table.column(col, width=width, minwidth=width, stretch=False)

    return table






class Tab:
    """Base class for every module tab.

    Inheritance contract:
      1. A subclass calls super().__init__(notebook, store, on_refresh, title).
      2. It adds its own widgets inside self.frame.
      3. It overrides refresh() so main.py can update every tab after a change.

    The helpers below are inherited by all five modules, which keeps their
    tab titles, tables and pop-ups consistent.
    """

    def __init__(self, notebook, store, on_refresh, title="") -> None:
        self.notebook = notebook
        self.store = store
        self.__on_refresh = on_refresh
        self.frame = ttk.Frame(notebook, padding=18)
        if title:
            self.set_title(title)

    def set_title(self, title):
        """Register self.frame as a tab in the left sidebar."""
        self.notebook.add(self.frame, text=title)

    def request_refresh(self):
        """Refresh every tab and save through the main app's callback."""
        self.__on_refresh()

    def clear_table(self, table):
        """Delete every row so the table can be rebuilt from the current data."""
        for row in table.get_children():
            table.delete(row)

    def show_info(self, title, message):
        """Show an information pop-up with the same style in every module."""
        messagebox.showinfo(title, message, parent=self.frame.winfo_toplevel())

    def show_warning(self, message):
        """Show the standard 'check your input' warning pop-up."""
        warn(message, parent=self.frame.winfo_toplevel())

    def ask_yes_no(self, title, message):
        """Ask for confirmation; returns True only when the user presses Yes."""
        return messagebox.askyesno(title, message, parent=self.frame.winfo_toplevel())

    def refresh(self):
        """Base version: each tab replaces this with its own refresh logic."""
        raise NotImplementedError("A tab must implement its own refresh().")
