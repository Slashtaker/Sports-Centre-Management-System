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
    return f"RM :{amount:.2f}"


def warn(message):
    messagebox.showwarning("Check your input", message)


def parse_id(text):
    return int(text.split(" - ")[0])


def set_choices(box, choices):
    box["values"] = choices
    if choices and box.get() not in choices:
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
        for widget in cal_frame.winfo_children():
            widget.destroy()
        month_lbl.config(text=f"{state['y']}-{state['m']:02d}")

        for col, name in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            tk.Label(cal_frame, text=name, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 9, "bold"), width=4).grid(row=0, column=col, pady=(0, 4))

        for row, week in enumerate(calendar.monthcalendar(state["y"], state["m"]), start=1):
            for col, day in enumerate(week):
                if day == 0:
                    continue
                d_str = f"{state['y']}-{state['m']:02d}-{day:02d}"
                selected = d_str == target_var.get()
                bg = "#0EA5E9" if selected else ("#E0F2FE" if d_str == today_str else "#F8FAFC")
                fg = "white" if selected else TEXT_MAIN

                tk.Button(
                    cal_frame, text=str(day), width=3, relief="flat", bg=bg, fg=fg,
                    cursor="hand2", command=lambda d=d_str: pick_day(d)
                ).grid(row=row, column=col, padx=2, pady=2)

    def shift(delta):
        month = state["m"] + delta
        if month == 0:
            state["y"], state["m"] = state["y"] - 1, 12
        elif month == 13:
            state["y"], state["m"] = state["y"] + 1, 1
        else:
            state["m"] = month
        render()

    tk.Button(header, text="<", width=3, relief="flat", bg=SKY_PRIMARY, fg="white", command=lambda: shift(-1)).pack(side="left")
    month_lbl.pack(side="left", expand=True)
    tk.Button(header, text=">", width=3, relief="flat", bg=SKY_PRIMARY, fg="white", command=lambda: shift(1)).pack(side="right")
    render()



class Tab:
    def __init__(self, notebook, store, on_refresh, title="") -> None:
        self.notebook = notebook
        self.store = store
        self.on_refresh = on_refresh
        self.frame = ttk.Frame(notebook, padding=18)
        if title:
            self.set_title(title)

    def set_title(self, title):
        """Register self.frame as a tab in the left sidebar."""
        self.notebook.add(self.frame, text=title)

    def clear_table(self, table):
        """Delete every row so the table can be rebuilt from the current data."""
        for row in table.get_children():
            table.delete(row)

    def show_info(self, title, message):
        """Show an information pop-up with the same style in every module."""
        messagebox.showinfo(title, message)

    def show_warning(self, message):
        """Show the standard 'check your input' warning pop-up."""
        warn(message)

    def refresh(self):
        """Base version: each tab replaces this with its own refresh logic."""
        raise NotImplementedError("A tab must implement its own refresh().")
