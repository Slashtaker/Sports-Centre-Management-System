"""
Main Application Controller & Shared Data Store
AMCS1034 Software Development Fundamentals - Practical Assignment
Option E: Sports Centre Management System
"""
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
    FONT_SMALL,
    FONT_TITLE,
    HEADER_BG,
    PLANS,
    SIDEBAR_BG,
    SIDEBAR_HOVER,
    SKY_DARK,
    SKY_PRIMARY,
    SKY_SOFT,
    TEXT_MAIN,
    TEXT_MUTED,
    Tab,
)


# ---------------------------------------------------------------- 1. Data Manager Class


class SportsCentreStore:
    """Centralized JSON repository with encapsulation for all 5 system modules."""

    def __init__(self, filepath):
        self.filepath = filepath
        self.today = str(date.today())
        self.__data: dict[str, Any] | None = None

    def days_from_now(self, n):
        """Return ISO date string offset by n days from today."""
        return str(date.today() + timedelta(days=n))

    def make_demo_data(self) -> dict[str, Any]:
        """Generate initial sample records across bookings, members, coaching, and matches."""
        return {
            "next_id": 20,
            "members": [
                {"id": 1, "name": "Aiman Hakim", "phone": "012-3456789", "dob": "2001-03-12", "plan": "Monthly", "expires": self.days_from_now(20)},
                {"id": 2, "name": "Mei Ling Tan", "phone": "013-2223344", "dob": "1995-07-30", "plan": "VIP", "expires": self.days_from_now(200)},
                {"id": 3, "name": "Ravi Kumar", "phone": "016-7788990", "dob": "1988-01-05", "plan": "Annual", "expires": self.days_from_now(90)},
                {"id": 4, "name": "Siti Aminah", "phone": "011-5566778", "dob": "2008-09-14", "plan": "Pay-As-You-Go", "expires": "-"},
            ],
            "bookings": [
                {"id": 1, "court": "B1", "date": self.today, "start": 18, "hours": 2, "member": 1, "paid": 36.0},
                {"id": 2, "court": "T1", "date": self.today, "start": 20, "hours": 1, "member": 0, "paid": 80.0},
                {"id": 3, "court": "F1", "date": self.today, "start": 16, "hours": 1, "member": 2, "paid": 45.0},
            ],
            "matches": [
                {"id": 1, "sport": "Badminton", "date": self.today, "player_a": 1, "player_b": 2, "score_a": 21, "score_b": 18},
                {"id": 2, "sport": "Tennis", "date": self.today, "player_a": 3, "player_b": 1, "score_a": 6, "score_b": 4},
            ],
            "payments": [
                {"date": self.today, "category": "Court Rental", "amount": 36.0, "reference": "Booking #1"},
                {"date": self.today, "category": "Court Rental", "amount": 80.0, "reference": "Booking #2"},
                {"date": self.today, "category": "Court Rental", "amount": 45.0, "reference": "Booking #3"},
                {"date": self.today, "category": "Membership", "amount": 60.0, "reference": "Member #1 (Monthly)"},
            ],
        }

    def finance_product_demo_data(self) -> dict[str, Any]:
        """Fallback retail inventory dataset for Finance POS integration."""
        return {
            "products": [
                {"id": 1, "name": "Mineral Water", "price": 2.0, "stock": 50},
                {"id": 2, "name": "Isotonic Drink", "price": 4.0, "stock": 40},
            ]
        }

    @property
    def data(self) -> dict[str, Any]:
        """Lazy-load and return the encapsulated application data dictionary."""
        if self.__data is None:
            self.__data = self.load()
        self.__data.setdefault("next_id", 20)
        self.__data.setdefault("members", [])
        self.__data.setdefault("bookings", [])
        self.__data.setdefault("matches", [])
        self.__data.setdefault("payments", [])
        return self.__data

    @data.setter
    def data(self, new_data: dict[str, Any]) -> None:
        """Validate and persist a replacement data dictionary."""
        if not isinstance(new_data, dict):
            raise TypeError("Data must be a dictionary.")
        self.__data = new_data
        self.save()

    def load(self, filepath: str | None = None) -> dict[str, Any]:
        """Read records from JSON disk storage with safe fallback to demo data."""
        target = filepath if filepath is not None else self.filepath
        try:
            with open(target, "r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, ValueError):
            return self.finance_product_demo_data() if filepath is not None else self.make_demo_data()

    def save(self, filepath: str | None = None, data: dict[str, Any] | None = None) -> None:
        """Persist records to JSON disk storage."""
        try:
            if filepath is not None and data is not None:
                with open(filepath, "w", encoding="utf-8") as file:
                    json.dump(data, file, indent=1)
            else:
                with open(self.filepath, "w", encoding="utf-8") as file:
                    json.dump(self.data, file, indent=1)
        except OSError as exc:
            print(f"Warning: Unable to save data file ({exc}).")

    def new_id(self) -> int:
        """Increment and return a unique integer record identifier."""
        next_id = self.data["next_id"]
        if not isinstance(next_id, int):
            raise TypeError("next_id must be an integer.")
        next_id += 1
        self.data["next_id"] = next_id
        return next_id

    def add_payment(self, category, amount, reference):
        """Append a financial transaction entry to the shared payments ledger."""
        self.data["payments"].append({
            "date": self.today,
            "category": category,
            "amount": round(float(amount), 2),
            "reference": reference,
        })

    def member_name(self, member_id):
        """Resolve a member ID to their display name."""
        if member_id == 0:
            return "Walk-in guest"
        for m in self.data["members"]:
            if m["id"] == member_id:
                return m["name"]
        return "Unknown"

    def member_discount(self, member_id):
        """Return active membership discount rate (0.0 to 0.25) for a member."""
        for m in self.data["members"]:
            if m["id"] == member_id:
                if m["expires"] == "-" or m["expires"] >= self.today:
                    return PLANS.get(m["plan"], [0, 0, 0])[1]
        return 0

    def member_plan_status(self, member_id):
        """Return (plan_name, discount_rate, is_active) tuple for UI hints."""
        if member_id == 0:
            return ("Walk-in", 0.0, True)
        for m in self.data["members"]:
            if m["id"] == member_id:
                plan = m.get("plan", "Pay-As-You-Go")
                expires = m.get("expires", "-")
                active = expires == "-" or expires >= self.today
                rate = PLANS.get(plan, [0, 0, 0])[1] if active else 0.0
                return (plan, rate, active)
        return ("Unknown", 0.0, False)

    def member_choices(self):
        """Build formatted 'ID - Name' options for customer dropdowns."""
        choices = ["0 - Walk-in guest"]
        for m in self.data["members"]:
            choices.append(f"{m['id']} - {m['name']}")
        return choices

    def find_booking(self, court_id, day, hour, ignore_booking_id=None):
        """Locate any booking occupying (court_id, day, hour), optionally ignoring one ID."""
        for b in self.data["bookings"]:
            if ignore_booking_id is not None and b["id"] == ignore_booking_id:
                continue
            if b["court"] == court_id and b["date"] == day and b["start"] <= hour < b["start"] + b["hours"]:
                return b
        return None

    def create_booking(self, court_id, day, start, hrs, member_id, price):
        """Create a new court booking record and log the rental payment."""
        booking_id = self.new_id()
        self.data["bookings"].append({
            "id": booking_id,
            "court": court_id,
            "date": day,
            "start": start,
            "hours": hrs,
            "member": member_id,
            "paid": round(float(price), 2),
        })
        self.add_payment("Court Rental", price, f"Booking #{booking_id}")
        return booking_id

    def update_booking(self, booking_id, court_id, day, start, hrs, member_id, new_price):
        """Modify an existing booking record and log any net fee difference."""
        for b in self.data["bookings"]:
            if b["id"] == booking_id:
                old_price = float(b.get("paid", 0.0))
                diff = round(float(new_price) - old_price, 2)
                b["court"] = court_id
                b["date"] = day
                b["start"] = start
                b["hours"] = hrs
                b["member"] = member_id
                b["paid"] = round(float(new_price), 2)
                if diff != 0:
                    label = f"Booking #{booking_id} Update" if diff > 0 else f"Booking #{booking_id} Partial Refund"
                    self.add_payment("Court Rental", diff, label)
                return True
        return False

    def cancel_booking(self, booking_id):
        """Delete a booking record and record a full refund in payments."""
        for b in self.data["bookings"]:
            if b["id"] == booking_id:
                self.data["bookings"].remove(b)
                self.add_payment("Court Rental", -b["paid"], f"Refund #{booking_id}")
                return True
        return False


# ---------------------------------------------------------------- 2. Fallback Module Tab


class PlaceholderTab(Tab):
    """Graceful fallback tab if an optional teammate module file is not yet present."""

    def __init__(self, notebook, store, on_refresh, title, module_desc):
        self.module_desc = module_desc
        super().__init__(notebook, store, on_refresh, title=title)
        card = tk.Frame(self.frame, bg=CARD_WHITE, padx=24, pady=24, highlightbackground=BORDER_GREY, highlightthickness=1)
        card.pack(fill="x", pady=12)
        tk.Label(card, text=title.strip(), bg=CARD_WHITE, fg=HEADER_BG, font=FONT_TITLE).pack(anchor="w")
        tk.Label(card, text=module_desc, bg=CARD_WHITE, fg=TEXT_MUTED, font=FONT_BODY, justify="left").pack(anchor="w", pady=(8, 0))

    def refresh(self):
        pass


# ---------------------------------------------------------------- 3. Main App Controller
class FloatingTabReminder:
    """Floating pill tooltip anchored beside hovered sidebar tabs."""

    def __init__(self, root):
        self._root = root
        self._win = None
        self._hide_job = None

    def show(self, anchor_widget, title, is_selected=False):
        self._cancel_hide()
        self.hide()

        win = tk.Toplevel(self._root)
        win.overrideredirect(True)
        try:
            win.attributes("-topmost", True)
        except tk.TclError:
            pass

        border_color = SKY_PRIMARY if is_selected else "#334155"
        outer = tk.Frame(win, bg=border_color, padx=1, pady=1)
        outer.pack()

        inner = tk.Frame(outer, bg="#0F172A", padx=10, pady=6)
        inner.pack()

        if is_selected:
            tk.Frame(inner, bg=SKY_PRIMARY, width=3, height=14).pack(
                side="left", padx=(0, 7)
            )

        tk.Label(
            inner,
            text=title,
            bg="#0F172A",
            fg="#F8FAFC",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        if is_selected:
            tk.Label(
                inner,
                text="  •  Active",
                bg="#0F172A",
                fg="#38BDF8",
                font=("Segoe UI", 8, "bold"),
            ).pack(side="left")

        win.update_idletasks()
        x = anchor_widget.winfo_rootx() + anchor_widget.winfo_width() + 8
        y = (
            anchor_widget.winfo_rooty()
            + (anchor_widget.winfo_height() - win.winfo_reqheight()) // 2
        )
        win.geometry(f"+{x}+{y}")
        self._win = win

    def schedule_hide(self, delay_ms=70):
        self._cancel_hide()
        self._hide_job = self._root.after(delay_ms, self.hide)

    def _cancel_hide(self):
        if self._hide_job is not None:
            self._root.after_cancel(self._hide_job)
            self._hide_job = None

    def hide(self):
        self._cancel_hide()
        if self._win is not None:
            try:
                self._win.destroy()
            except tk.TclError:
                pass
            self._win = None


class SidebarNotebook(tk.Frame):
    """Drop-in replacement for ttk.Notebook with tab logos, collapse/expand, and hover reminders."""

    EXPANDED_WIDTH = 220
    COLLAPSED_WIDTH = 64

    def __init__(self, parent, tooltip_selected_only=False):
        super().__init__(parent, bg=BG_MAIN)
        self._tabs = []
        self._active_idx = None
        self._hovered_idx = None
        self._collapsed = False
        self._anim_job = None
        self._tooltip_selected_only = tooltip_selected_only

        top = self.winfo_toplevel()
        self._tooltip = FloatingTabReminder(top)
        top.bind("<Control-b>", lambda _e: self.toggle_sidebar(), add="+")
        top.bind("<FocusOut>", lambda _e: self._tooltip.hide(), add="+")

        # Left collapsible navigation rail
        self._rail = tk.Frame(self, bg=SIDEBAR_BG, width=self.EXPANDED_WIDTH)
        self._rail.pack(side="left", fill="y")
        self._rail.pack_propagate(False)

        # Top control bar (title + collapse/expand toggle)
        self._rail_header = tk.Frame(self._rail, bg=SIDEBAR_BG, height=44)
        self._rail_header.pack(fill="x", pady=(6, 4))
        self._rail_header.pack_propagate(False)

        self._nav_title = tk.Label(
            self._rail_header,
            text="MODULES",
            bg=SIDEBAR_BG,
            fg="#64748B",
            font=("Segoe UI", 8, "bold"),
        )
        self._nav_title.pack(side="left", padx=(18, 0))

        self._toggle_btn = tk.Label(
            self._rail_header,
            text="◀",
            bg="#1E293B",
            fg="#E2E8F0",
            font=("Segoe UI", 10, "bold"),
            width=3,
            pady=3,
            cursor="hand2",
        )
        self._toggle_btn.pack(side="right", padx=(0, 12))
        self._toggle_btn.bind("<Button-1>", lambda _e: self.toggle_sidebar())
        self._toggle_btn.bind("<Enter>", self._on_toggle_enter)
        self._toggle_btn.bind("<Leave>", self._on_toggle_leave)

        # Subtle horizontal divider
        tk.Frame(self._rail, bg="#1E293B", height=1).pack(
            fill="x", padx=10, pady=(0, 8)
        )

        # Tab items container
        self._tab_list = tk.Frame(self._rail, bg=SIDEBAR_BG)
        self._tab_list.pack(fill="both", expand=True)

        # Right content viewport
        self._content = tk.Frame(self, bg=BG_MAIN)
        self._content.pack(side="left", fill="both", expand=True)

    # ------------------------------------------------- Public Notebook API

    def add(self, frame, text="", icon=None):
        """Register a module frame and create its icon + label row in the sidebar."""
        clean_title = text.strip()
        icon_key = icon or self._infer_icon_key(clean_title)
        idx = len(self._tabs)

        row = tk.Frame(self._tab_list, bg=SIDEBAR_BG, height=48, cursor="hand2")
        row.pack(fill="x", pady=2)
        row.pack_propagate(False)

        accent = tk.Frame(row, bg=SIDEBAR_BG, width=4)
        accent.pack(side="left", fill="y")

        canvas = tk.Canvas(
            row,
            width=26,
            height=26,
            bg=SIDEBAR_BG,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        canvas.pack(side="left", padx=(14, 10), pady=11)

        label = tk.Label(
            row,
            text=clean_title,
            bg=SIDEBAR_BG,
            fg="#CBD5E1",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            cursor="hand2",
        )
        label.pack(side="left", fill="x", expand=True, padx=(0, 10))

        entry = {
            "index": idx,
            "title": clean_title,
            "icon_key": icon_key,
            "frame": frame,
            "row": row,
            "accent": accent,
            "canvas": canvas,
            "label": label,
        }
        self._tabs.append(entry)

        for widget in (row, accent, canvas, label):
            widget.bind("<Button-1>", lambda _e, i=idx: self.select(i))
            widget.bind("<Enter>", lambda _e, i=idx: self._on_tab_enter(i))
            widget.bind("<Leave>", lambda _e, i=idx: self._on_tab_leave(i))

        self._apply_row_style(entry)
        if idx == 0:
            self.select(0)

    def select(self, index):
        """Switch the visible content frame to the selected tab index."""
        if not (0 <= index < len(self._tabs)):
            return
        if self._active_idx is not None and self._active_idx != index:
            self._tabs[self._active_idx]["frame"].pack_forget()

        self._active_idx = index
        self._tabs[index]["frame"].pack(in_=self._content, fill="both", expand=True)
        self._refresh_all_styles()

        # Refresh floating reminder if cursor is already on this tab
        if self._hovered_idx == index:
            tab = self._tabs[index]
            self._tooltip.show(tab["row"], tab["title"], is_selected=True)

    # ------------------------------------------------- Collapse / Expand

    def toggle_sidebar(self):
        """Minimize the sidebar to the left or slide it back out."""
        self._tooltip.hide()
        self._collapsed = not self._collapsed

        if self._collapsed:
            self._nav_title.pack_forget()
            self._toggle_btn.pack_forget()
            self._toggle_btn.configure(text="▶")
            self._toggle_btn.pack(expand=True)

            for tab in self._tabs:
                tab["label"].pack_forget()
                tab["canvas"].pack_configure(padx=(15, 0))

            self._animate_rail(self.COLLAPSED_WIDTH)
        else:
            self._toggle_btn.pack_forget()
            self._toggle_btn.configure(text="◀")
            self._nav_title.pack(side="left", padx=(18, 0))
            self._toggle_btn.pack(side="right", padx=(0, 12))

            def _restore_labels():
                for tab in self._tabs:
                    tab["canvas"].pack_configure(padx=(14, 10))
                    tab["label"].pack(side="left", fill="x", expand=True, padx=(0, 10))

            self._animate_rail(self.EXPANDED_WIDTH, on_done=_restore_labels)

    def _animate_rail(self, target_w, steps=6, on_done=None):
        if self._anim_job is not None:
            self.after_cancel(self._anim_job)
            self._anim_job = None

        current_w = self._rail.winfo_width() or (
            self.EXPANDED_WIDTH if self._collapsed else self.COLLAPSED_WIDTH
        )
        delta = (target_w - current_w) / steps

        def _step(i):
            if i >= steps:
                self._rail.configure(width=target_w)
                self._anim_job = None
                if on_done:
                    on_done()
                return
            self._rail.configure(width=int(current_w + delta * i))
            self._anim_job = self.after(12, lambda: _step(i + 1))

        _step(1)

    # ------------------------------------------------- Hover & Tooltips

    def _on_tab_enter(self, idx):
        self._hovered_idx = idx
        tab = self._tabs[idx]
        self._apply_row_style(tab)

        is_selected = idx == self._active_idx
        if is_selected or not self._tooltip_selected_only or self._collapsed:
            self._tooltip.show(tab["row"], tab["title"], is_selected=is_selected)

    def _on_tab_leave(self, idx):
        if self._hovered_idx == idx:
            self._hovered_idx = None
        self._apply_row_style(self._tabs[idx])
        self._tooltip.schedule_hide(70)

    def _on_toggle_enter(self, _event=None):
        self._toggle_btn.configure(bg=SKY_PRIMARY, fg="#FFFFFF")
        tip = "Expand sidebar (Ctrl+B)" if self._collapsed else "Minimize sidebar (Ctrl+B)"
        self._tooltip.show(self._toggle_btn, tip, is_selected=False)

    def _on_toggle_leave(self, _event=None):
        self._toggle_btn.configure(bg="#1E293B", fg="#E2E8F0")
        self._tooltip.schedule_hide(70)

    # ------------------------------------------------- Styling & Vector Logos

    def _refresh_all_styles(self):
        for tab in self._tabs:
            self._apply_row_style(tab)

    def _apply_row_style(self, tab):
        idx = tab["index"]
        is_selected = idx == self._active_idx
        is_hovered = idx == self._hovered_idx

        if is_selected:
            bg = BG_MAIN
            fg = SKY_PRIMARY
            accent_bg = SKY_PRIMARY
        elif is_hovered:
            bg = SIDEBAR_HOVER
            fg = "#FFFFFF"
            accent_bg = SIDEBAR_HOVER
        else:
            bg = SIDEBAR_BG
            fg = "#CBD5E1"
            accent_bg = SIDEBAR_BG

        tab["row"].configure(bg=bg)
        tab["accent"].configure(bg=accent_bg)
        tab["canvas"].configure(bg=bg)
        tab["label"].configure(bg=bg, fg=fg)
        self._draw_logo(tab["canvas"], tab["icon_key"], fg)

    @staticmethod
    def _infer_icon_key(title):
        t = title.lower()
        if "booking" in t or "court" in t:
            return "court"
        if "member" in t:
            return "member"
        if "coach" in t or "class" in t:
            return "coaching"
        if "rank" in t or "player" in t:
            return "ranking"
        if "finance" in t or "billing" in t:
            return "finance"
        return "default"

    @staticmethod
    def _draw_logo(canvas, icon_key, color):
        """Draw crisp vector icons directly on a 26x26 canvas (zero image files required)."""
        canvas.delete("all")

        if icon_key == "court":
            # Sports court outline + center net + service boxes
            canvas.create_rectangle(3, 5, 23, 21, outline=color, width=1.8)
            canvas.create_line(13, 5, 13, 21, fill=color, width=1.6)
            canvas.create_line(8, 5, 8, 21, fill=color, width=1.2)
            canvas.create_line(18, 5, 18, 21, fill=color, width=1.2)
            canvas.create_line(3, 13, 8, 13, fill=color, width=1.2)
            canvas.create_line(18, 13, 23, 13, fill=color, width=1.2)

        elif icon_key == "member":
            # Member profile silhouette
            canvas.create_oval(9, 4, 17, 12, outline=color, width=1.8)
            canvas.create_arc(
                4, 13, 22, 27, start=0, extent=180,
                style="arc", outline=color, width=1.8,
            )

        elif icon_key == "coaching":
            # Coach clipboard with checklist lines
            canvas.create_rectangle(6, 5, 20, 22, outline=color, width=1.8)
            canvas.create_rectangle(10, 3, 16, 7, fill=color, outline=color)
            canvas.create_line(9, 11, 17, 11, fill=color, width=1.5)
            canvas.create_line(9, 15, 17, 15, fill=color, width=1.5)
            canvas.create_line(9, 19, 14, 19, fill=color, width=1.5)

        elif icon_key == "ranking":
            # 3-tier winners podium + crown dot
            canvas.create_rectangle(3, 13, 9, 21, outline=color, width=1.6)
            canvas.create_rectangle(9, 8, 17, 21, outline=color, width=1.8)
            canvas.create_rectangle(17, 15, 23, 21, outline=color, width=1.6)
            canvas.create_oval(11, 3, 15, 7, fill=color, outline=color)

        elif icon_key == "finance":
            # Rising revenue bar chart
            canvas.create_line(3, 21, 23, 21, fill=color, width=1.6)
            canvas.create_rectangle(5, 15, 9, 21, fill=color, outline=color)
            canvas.create_rectangle(11, 11, 15, 21, fill=color, outline=color)
            canvas.create_rectangle(17, 6, 21, 21, fill=color, outline=color)

        else:
            # Default 2x2 grid icon
            for x1, y1, x2, y2 in (
                (4, 4, 11, 11), (15, 4, 22, 11),
                (4, 15, 11, 22), (15, 15, 22, 22),
            ):
                canvas.create_rectangle(x1, y1, x2, y2, outline=color, width=1.6)

class ProgramFormat:
    """Top-level desktop window integrating all 5 Option E Sports Centre modules."""

    def __init__(self, root):
        self.root = root
        self.root.title("Sports Centre Management System - Option E")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(1320, max(900, screen_w - 60))
        win_h = min(820, max(580, screen_h - 90))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2 - 15)

        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(min(960, screen_w - 40), min(560, screen_h - 80))

        # Auto-maximize on compact laptop displays so more rows stay visible
        if screen_w <= 1366 or screen_h <= 820:
            try:
                self.root.state("zoomed")
            except tk.TclError:
                pass
        self.root.configure(bg=BG_MAIN)

        self.store = SportsCentreStore(DATA_FILE)
        self.setup_styles()

        # Modern Top Header Bar
        header_wrap = tk.Frame(self.root, bg=BORDER_GREY)
        header_wrap.pack(fill="x")

        header = tk.Frame(header_wrap, bg=CARD_WHITE, height=58, padx=22)
        header.pack(fill="x", pady=(0, 1))
        header.pack_propagate(False)

        brand_dot = tk.Frame(header, bg=SKY_PRIMARY, width=10, height=26)
        brand_dot.pack(side="left", pady=16, padx=(0, 12))

        tk.Label(
            header,
            text="SPORTS CENTRE MANAGEMENT SYSTEM",
            bg=CARD_WHITE,
            fg=HEADER_BG,
            font=FONT_TITLE,
        ).pack(side="left", pady=14)

        tk.Label(
            header,
            text="AMCS1034 Option E  •  5 Integrated Modules",
            bg=SKY_SOFT,
            fg=SKY_DARK,
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=3,
        ).pack(side="left", padx=14, pady=16)

        tk.Label(
            header,
            text=f"Today: {self.store.today}",
            bg="#F8FAFC",
            fg=TEXT_MAIN,
            font=FONT_BOLD,
            padx=12,
            pady=4,
            highlightbackground=BORDER_GREY,
            highlightthickness=1,
        ).pack(side="right", pady=14)

        # Sidebar Notebook
# Collapsible Icon Sidebar Notebook
        self.notebook = SidebarNotebook(self.root)
        self.notebook.pack(fill="both", expand=True)

        # Register all 5 Option E Modules in specification order
        self.tabs = []
        self._register_modules()
        self.refresh_all()

    def _register_modules(self):
        """Import and mount each module tab safely so missing files never crash startup."""
        from court_booking import BookingTab
        self.tabs.append(BookingTab(self.notebook, self.store, self.refresh_all))

        try:
            from membership import MembershipTab
            self.tabs.append(MembershipTab(self.notebook, self.store, self.refresh_all))
        except ImportError:
            self.tabs.append(PlaceholderTab(
                self.notebook, self.store, self.refresh_all,
                "  Membership", "Place membership.py in the project folder to enable Module 2."
            ))

        try:
            from coaching import CoachingTab
            self.tabs.append(CoachingTab(self.notebook, self.store, self.refresh_all))
        except ImportError:
            self.tabs.append(PlaceholderTab(
                self.notebook, self.store, self.refresh_all,
                "  Coaching & Classes", "Place coaching.py in the project folder to enable Module 3."
            ))

        try:
            from ranking import RankingTab
            self.tabs.append(RankingTab(self.notebook, self.store, self.refresh_all))
        except ImportError:
            self.tabs.append(PlaceholderTab(
                self.notebook, self.store, self.refresh_all,
                "  Player Rankings", "Place ranking.py in the project folder to enable Module 4."
            ))

        try:
            from Finance import FinanceTab
            self.tabs.append(FinanceTab(self.notebook, self.store, self.refresh_all))
        except ImportError:
            self.tabs.append(PlaceholderTab(
                self.notebook, self.store, self.refresh_all,
                "  Billing & Finance", "Place Finance.py in the project folder to enable Module 5."
            ))

    def setup_styles(self):
        """Configure a cohesive flat SaaS theme across ttk widgets."""
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("TFrame", background=BG_MAIN)
        style.configure("Card.TFrame", background=CARD_WHITE)
        style.configure("TLabel", background=BG_MAIN, foreground=TEXT_MAIN, font=FONT_BODY)
        style.configure("Card.TLabel", background=CARD_WHITE, foreground=TEXT_MAIN, font=FONT_BODY)
        style.configure("CardBold.TLabel", background=CARD_WHITE, foreground=TEXT_MAIN, font=FONT_BOLD)
        style.configure("Muted.TLabel", background=BG_MAIN, foreground=TEXT_MUTED, font=FONT_SMALL)
        style.configure("CardMuted.TLabel", background=CARD_WHITE, foreground=TEXT_MUTED, font=FONT_SMALL)

        style.configure("TLabelframe", background=CARD_WHITE, bordercolor=BORDER_GREY, relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=BG_MAIN, foreground=TEXT_MAIN, font=FONT_BOLD)

        style.configure(
            "TCombobox",
            fieldbackground=CARD_WHITE,
            background="#F8FAFC",
            foreground=TEXT_MAIN,
            bordercolor=BORDER_GREY,
            lightcolor=SKY_PRIMARY,
            darkcolor=BORDER_GREY,
            arrowcolor=TEXT_MAIN,
            padding=[8, 5],
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", CARD_WHITE), ("disabled", "#F1F5F9")],
            bordercolor=[("focus", SKY_PRIMARY), ("active", SKY_PRIMARY)],
        )

        style.configure(
            "TEntry",
            fieldbackground=CARD_WHITE,
            foreground=TEXT_MAIN,
            bordercolor=BORDER_GREY,
            lightcolor=SKY_PRIMARY,
            darkcolor=BORDER_GREY,
            padding=[8, 5],
        )
        style.map(
            "TEntry",
            bordercolor=[("focus", SKY_PRIMARY), ("active", SKY_PRIMARY)],
        )

        style.configure(
            "Primary.TButton",
            background=SKY_PRIMARY,
            foreground="white",
            font=FONT_BOLD,
            padding=[16, 7],
            borderwidth=0,
        )
        style.map("Primary.TButton", background=[("active", SKY_DARK)])

        style.configure(
            "Secondary.TButton",
            background=SKY_SOFT,
            foreground=SKY_DARK,
            font=FONT_BOLD,
            padding=[12, 6],
            borderwidth=0,
        )
        style.map("Secondary.TButton", background=[("active", "#BAE6FD")])

        style.configure(
            "Ghost.TButton",
            background="#E2E8F0",
            foreground=TEXT_MAIN,
            font=FONT_BOLD,
            padding=[9, 5],
            borderwidth=0,
        )
        style.map("Ghost.TButton", background=[("active", "#CBD5E1")])

        style.configure(
            "Danger.TButton",
            background="#FEE2E2",
            foreground="#B91C1C",
            font=FONT_BOLD,
            padding=[14, 6],
            borderwidth=0,
        )
        style.map("Danger.TButton", background=[("active", "#FECACA")])

        style.configure(
            "Treeview",
            background=CARD_WHITE,
            fieldbackground=CARD_WHITE,
            foreground=TEXT_MAIN,
            font=FONT_BODY,
            rowheight=32,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#F8FAFC",
            foreground="#475569",
            font=("Segoe UI", 9, "bold"),
            padding=[10, 8],
            borderwidth=1,
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", SKY_SOFT)],
            foreground=[("selected", HEADER_BG)],
        )

        style.configure("Left.TNotebook", tabposition="wn", background=SIDEBAR_BG, borderwidth=0)
        style.configure(
            "Left.TNotebook.Tab",
            width=21,
            padding=[20, 15],
            anchor="w",
            background=SIDEBAR_BG,
            foreground="#CBD5E1",
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
        )
        style.map(
            "Left.TNotebook.Tab",
            background=[("selected", BG_MAIN), ("active", SIDEBAR_HOVER)],
            foreground=[("selected", SKY_PRIMARY), ("active", "white")],
            padding=[("selected", [20, 15]), ("active", [20, 15])],
            expand=[("selected", [0, 0, 0, 0])],
        )

    def refresh_all(self):
        """Save all changes to disk and refresh every active module tab."""
        self.store.save()
        for tab in self.tabs:
            tab.refresh()


if __name__ == "__main__":
    root = tk.Tk()
    app = ProgramFormat(root)
    root.mainloop()