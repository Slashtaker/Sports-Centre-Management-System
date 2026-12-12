"""
Shared UI Helpers, Theme Constants & Base Tab Class
AMCS1034 Software Development Fundamentals - Practical Assignment
Option E: Sports Centre Management System
"""
import calendar
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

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

# Modern SaaS Color Palette & Typography
HEADER_BG = "#0F172A"
SIDEBAR_BG = "#0F172A"
SIDEBAR_HOVER = "#1E293B"
SKY_BLUE = "#7DD3FC"
SKY_HOVER = "#38BDF8"
SKY_PRIMARY = "#0284C7"
SKY_DARK = "#0369A1"
SKY_SOFT = "#E0F2FE"

BG_MAIN = "#F1F5F9"
CARD_WHITE = "#FFFFFF"
BORDER_GREY = "#CBD5E1"
BORDER_LIGHT = "#E2E8F0"
TEXT_MAIN = "#1E293B"
TEXT_MUTED = "#64748B"

SUCCESS_BG = "#DCFCE7"
SUCCESS_HOVER = "#86EFAC"
SUCCESS_TEXT = "#166534"

DANGER_BG = "#FEE2E2"
DANGER_HOVER = "#FCA5A5"
DANGER_TEXT = "#991B1B"

AMBER_BG = "#FEF3C7"
AMBER_TEXT = "#92400E"

PAST_BG = "#F1F5F9"
PAST_TEXT = "#94A3B8"

FONT_SMALL = ("Segoe UI", 9)
FONT_BODY = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SUBTITLE = ("Segoe UI", 11, "bold")
FONT_TITLE = ("Segoe UI", 15, "bold")
FONT_KPI = ("Segoe UI", 16, "bold")


# ---------------------------------------------------------------- Simple Helpers

def normalize_sport(sport):
    """Convert the legacy sports label to its current canonical name."""
    if isinstance(sport, str) and sport.strip().casefold() == "table tennis":
        return "Tennis"
    return sport


def money(amount):
    """Format a numeric value into Malaysian Ringgit currency text."""
    return f"RM {float(amount):.2f}"


def warn(message):
    """Display a standardized input validation warning dialog."""
    messagebox.showwarning("Check your input", message)


def parse_id(text):
    """Extract the leading integer ID from a 'ID - Label' formatted string."""
    try:
        return int(str(text).split(" - ")[0].strip())
    except (ValueError, IndexError):
        return 0


def set_choices(box, choices):
    """Safely update Combobox options while preserving a valid current value."""
    box["values"] = choices
    if choices and box.get() not in choices:
        box.set(choices[0])


def make_table(parent, columns, height, widths):
    """Create a bordered ttk.Treeview table paired with a vertical scrollbar."""
    wrapper = tk.Frame(
        parent,
        bg=CARD_WHITE,
        highlightbackground=BORDER_GREY,
        highlightthickness=1,
    )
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
    """Base parent class inherited by every module tab in the sidebar notebook."""

    def __init__(self, notebook, store, on_refresh, title="") -> None:
        self.notebook = notebook
        self.store = store
        self.on_refresh = on_refresh
        self._hscroll_visible = False

        # Scrollable outer container so every module fits smaller screens
        self._outer = ttk.Frame(notebook)
        self._outer.rowconfigure(0, weight=1)
        self._outer.columnconfigure(0, weight=1)

        self._canvas = tk.Canvas(
            self._outer,
            bg=BG_MAIN,
            highlightthickness=0,
            borderwidth=0,
            yscrollincrement=20,
            xscrollincrement=20,
        )
        self._vscroll = ttk.Scrollbar(
            self._outer,
            orient="vertical",
            command=self._canvas.yview,
        )
        self._hscroll = ttk.Scrollbar(
            self._outer,
            orient="horizontal",
            command=self._canvas.xview,
        )
        self._canvas.configure(
            yscrollcommand=self._vscroll.set,
            xscrollcommand=self._hscroll.set,
        )

        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._vscroll.grid(row=0, column=1, sticky="ns")
        self._hscroll.grid(row=1, column=0, sticky="ew")
        self._hscroll.grid_remove()

        # Inner content frame used by all 5 child module tabs
        self.frame = ttk.Frame(self._canvas, padding=14)
        self._window_id = self._canvas.create_window(
            (0, 0), window=self.frame, anchor="nw"
        )

        self.frame.bind("<Configure>", self._sync_scrollregion)
        self._canvas.bind("<Configure>", self._sync_canvas_width)

        # Enable mouse-wheel scrolling while cursor is inside this tab
        self._outer.bind("<Enter>", self._bind_mousewheel)
        self._outer.bind("<Leave>", self._unbind_mousewheel)

        if title:
            self.set_title(title)

    def _sync_scrollregion(self, _event=None):
        """Recalculate scrollable bounds whenever inner content resizes."""
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        self._sync_canvas_width()

    def _sync_canvas_width(self, event=None):
        """Fill available width on wide screens; enable horizontal scroll on narrow screens."""
        canvas_w = event.width if event is not None else self._canvas.winfo_width()
        req_w = self.frame.winfo_reqwidth()
        if canvas_w <= 1:
            return
        self._canvas.itemconfigure(self._window_id, width=max(canvas_w, req_w))
        need_hscroll = req_w > canvas_w + 2
        if need_hscroll != self._hscroll_visible:
            self._hscroll_visible = need_hscroll
            if need_hscroll:
                self._hscroll.grid()
            else:
                self._hscroll.grid_remove()

    def _on_mousewheel(self, event):
        """Scroll tab content vertically without hijacking Treeview or dropdown scrolling."""
        widget = getattr(event, "widget", None)
        if widget is not None and widget.winfo_class() in ("Treeview", "Listbox"):
            return
        if self._canvas.yview() == (0.0, 1.0):
            return
        if getattr(event, "num", None) == 4:
            self._canvas.yview_scroll(-2, "units")
        elif getattr(event, "num", None) == 5:
            self._canvas.yview_scroll(2, "units")
        elif getattr(event, "delta", 0):
            units = -2 if event.delta > 0 else 2
            self._canvas.yview_scroll(units, "units")

    def _bind_mousewheel(self, _event=None):
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind_all("<Button-4>", self._on_mousewheel)
        self._canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _unbind_mousewheel(self, _event=None):
        self._canvas.unbind_all("<MouseWheel>")
        self._canvas.unbind_all("<Button-4>")
        self._canvas.unbind_all("<Button-5>")

    def set_title(self, title):
        """Register the scrollable tab container in the left sidebar."""
        self.notebook.add(self._outer, text=title)

    def clear_table(self, table):
        """Delete every row so the table can be rebuilt from current records."""
        for row in table.get_children():
            table.delete(row)

    def show_info(self, title, message):
        """Show an information pop-up with a consistent style across modules."""
        messagebox.showinfo(title, message)

    def show_warning(self, message):
        """Show the standard 'check your input' warning pop-up."""
        warn(message)

    def refresh(self):
        """Base version: each subclass overrides this with its own refresh logic."""
        raise NotImplementedError("A tab must implement its own refresh().")