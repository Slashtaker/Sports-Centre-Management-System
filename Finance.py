"""
Module 5: Billing, Payments & Finance Module
Author: Yong Zheng Hang
Description:
    Generates daily revenue summaries separating Court Rentals, Coaching,
    Retail Sales, and Membership fees. Includes a Retail POS checkout with
    stock management, full payment record CRUD, and daily financial report export.
"""
import csv
import tkinter as tk
from datetime import date, timedelta
from tkinter import filedialog, messagebox, ttk

from tkcalendar import DateEntry

from Utils import (
    BORDER_GREY,
    CARD_WHITE,
    FONT_BOLD,
    FONT_SMALL,
    FONT_TITLE,
    HEADER_BG,
    SKY_PRIMARY,
    TEXT_MUTED,
    Tab,
    make_table,
    money,
    parse_id,
    set_choices,
)

PRODUCTS_FILE = "sports_centre_products.json"
REVENUE_CATEGORIES = ("Court Rental", "Coaching", "Retail Sales", "Membership")

DEFAULT_PRODUCTS = [
    {"id": 1, "name": "Mineral Water (500ml)", "price": 2.50, "stock": 60},
    {"id": 2, "name": "Isotonic Sports Drink", "price": 4.50, "stock": 45},
    {"id": 3, "name": "Shuttlecock Tube (12pcs)", "price": 68.00, "stock": 20},
    {"id": 4, "name": "Tennis Ball Can (3pcs)", "price": 26.00, "stock": 25},
    {"id": 5, "name": "Microfiber Towel Rental", "price": 5.00, "stock": 30},
]


def classify_amount_status(amount):
    """Classify a transaction amount into a human-readable billing status via match-case."""
    amt = float(amount)
    match amt:
        case x if x > 0:
            return "Paid"
        case x if x < 0:
            return "Refund"
        case _:
            return "Zero"


class FinanceTab(Tab):
    """Billing, Retail POS, Payments Ledger & Daily Revenue Summary tab."""

    def __init__(self, notebook, store, on_refresh):
        self.__products_file = PRODUCTS_FILE
        self.__products_data = self._load_products(store)
        self.__editing_tx_index = None

        self.summary_date_var = tk.StringVar(value=store.today)
        self.view_mode_var = tk.StringVar(value="Selected Date")
        self.cat_filter_var = tk.StringVar(value="All Categories")
        self.search_ref_var = tk.StringVar()

        # Retail POS variables
        self.pos_product_var = tk.StringVar()
        self.pos_qty_var = tk.StringVar(value="1")

        # Manual Payment / Billing CRUD variables
        self.tx_date_var = tk.StringVar(value=store.today)
        self.tx_cat_var = tk.StringVar(value="Retail Sales")
        self.tx_amount_var = tk.StringVar(value="10.00")
        self.tx_ref_var = tk.StringVar(value="")

        super().__init__(notebook, store, on_refresh, title="  Billing & Finance")
        self.build_ui()

    @property
    def editing_tx_index(self):
        """Return index of transaction currently being edited, or None in create mode."""
        return self.__editing_tx_index

    @editing_tx_index.setter
    def editing_tx_index(self, value):
        self.__editing_tx_index = value
        if hasattr(self, "tx_save_btn"):
            self.tx_save_btn.config(text="Record Entry" if value is None else f"Update Tx #{value + 1}")

    def _load_products(self, store):
        """Load retail inventory from dedicated JSON file with safe defaults."""
        loaded = store.load(self.__products_file)
        products = loaded.get("products") if isinstance(loaded, dict) else None
        if not products or len(products) < 3:
            data = {"products": [dict(p) for p in DEFAULT_PRODUCTS]}
            store.save(self.__products_file, data)
            return data
        return loaded

    def _save_products(self):
        """Persist updated retail inventory counts back to JSON."""
        self.store.save(self.__products_file, self.__products_data)

    def build_ui(self):
        """Construct the Billing, Payments & Daily Revenue Summary UI."""
        # Top Header & Daily Date Navigation Bar
        header = ttk.Frame(self.frame)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="Billing, Payments & Daily Revenue Summary", font=FONT_TITLE).pack(side="left")

        date_ctrl = ttk.Frame(header)
        date_ctrl.pack(side="right")
        ttk.Label(date_ctrl, text="Report Date:", font=FONT_BOLD).pack(side="left", padx=(0, 4))
        ttk.Button(date_ctrl, text="<", style="Ghost.TButton", width=3, command=lambda: self.shift_date(-1)).pack(side="left", padx=2)
        date_entry = ttk.Entry(date_ctrl, textvariable=self.summary_date_var, width=11)
        date_entry.pack(side="left", padx=2)
        date_entry.bind("<Return>", lambda _e: self.refresh())
        ttk.Button(date_ctrl, text=">", style="Ghost.TButton", width=3, command=lambda: self.shift_date(1)).pack(side="left", padx=2)
        ttk.Button(date_ctrl, text="Today", style="Secondary.TButton", command=self.jump_today).pack(side="left", padx=(4, 8))

        mode_box = ttk.Combobox(
            date_ctrl,
            textvariable=self.view_mode_var,
            values=["Selected Date", "All Dates"],
            state="readonly",
            width=13,
        )
        mode_box.pack(side="left")
        mode_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        # 5 Revenue Summary KPI Cards (4 Required Categories + Grand Total)
        kpi_row = ttk.Frame(self.frame)
        kpi_row.pack(fill="x", pady=(0, 10))
        for i in range(5):
            kpi_row.columnconfigure(i, weight=1, uniform="fkpi")

        self.kpi_court = self._kpi_card(kpi_row, 0, "COURT RENTAL", "RM 0.00", "0 tx", SKY_PRIMARY, (0, 5))
        self.kpi_coach = self._kpi_card(kpi_row, 1, "COACHING", "RM 0.00", "0 tx", "#8B5CF6", (5, 5))
        self.kpi_retail = self._kpi_card(kpi_row, 2, "RETAIL SALES", "RM 0.00", "0 tx", "#F59E0B", (5, 5))
        self.kpi_member = self._kpi_card(kpi_row, 3, "MEMBERSHIP", "RM 0.00", "0 tx", "#10B981", (5, 5))
        self.kpi_total = self._kpi_card(kpi_row, 4, "NET TOTAL REVENUE", "RM 0.00", "Combined", HEADER_BG, (5, 0))

        # Two-Column Operations Row: Retail POS (Left) + Payment CRUD Form (Right)
        ops_row = ttk.Frame(self.frame)
        ops_row.pack(fill="x", pady=4)
        ops_row.columnconfigure(0, weight=1)
        ops_row.columnconfigure(1, weight=1)

        # Left Card: Retail Point-of-Sale
        pos_card = ttk.LabelFrame(ops_row, text="Retail Point-of-Sale (POS)", padding=10)
        pos_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        ttk.Label(pos_card, text="Product Item", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=4)
        self.pos_box = ttk.Combobox(pos_card, textvariable=self.pos_product_var, state="readonly", width=30)
        self.pos_box.grid(row=1, column=0, padx=4, pady=(3, 6))
        self.pos_box.bind("<<ComboboxSelected>>", lambda _e: self._update_pos_preview())

        ttk.Label(pos_card, text="Qty", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=4)
        qty_entry = ttk.Entry(pos_card, textvariable=self.pos_qty_var, width=6)
        qty_entry.grid(row=1, column=1, padx=4, pady=(3, 6))
        self.pos_qty_var.trace_add("write", lambda *_a: self._update_pos_preview())

        self.pos_total_lbl = ttk.Label(pos_card, text="Subtotal: RM 0.00", style="Card.TLabel", font=FONT_BOLD, foreground=SKY_PRIMARY)
        self.pos_total_lbl.grid(row=2, column=0, sticky="w", padx=4)

        pos_btns = tk.Frame(pos_card, bg=CARD_WHITE)
        pos_btns.grid(row=2, column=1, columnspan=2, sticky="e", padx=4)
        ttk.Button(pos_btns, text="Checkout Sale", style="Primary.TButton", command=self.record_retail_sale).pack(side="left", padx=(0, 4))
        ttk.Button(pos_btns, text="+10 Stock", style="Secondary.TButton", command=self.restock_selected_product).pack(side="left")

        # Right Card: Billing / Payment Entry & Edit
        tx_card = ttk.LabelFrame(ops_row, text="Billing & Payment Record (Create / Edit)", padding=10)
        tx_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        ttk.Label(tx_card, text="Category", style="CardBold.TLabel").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Combobox(tx_card, textvariable=self.tx_cat_var, values=list(REVENUE_CATEGORIES), state="readonly", width=14).grid(
            row=1, column=0, padx=4, pady=(3, 6)
        )

        ttk.Label(tx_card, text="Amount (RM)", style="CardBold.TLabel").grid(row=0, column=1, sticky="w", padx=4)
        ttk.Entry(tx_card, textvariable=self.tx_amount_var, width=10).grid(row=1, column=1, padx=4, pady=(3, 6))

        ttk.Label(tx_card, text="Reference / Note", style="CardBold.TLabel").grid(row=0, column=2, sticky="w", padx=4)
        ttk.Entry(tx_card, textvariable=self.tx_ref_var, width=22).grid(row=1, column=2, padx=4, pady=(3, 6))

        ttk.Label(tx_card, text="Date:", style="CardBold.TLabel").grid(row=2, column=0, sticky="w", padx=4)
        self.date_entry = DateEntry(
            tx_card,
            textvariable=self.tx_date_var,
            width=11,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.date_entry.grid(row=2, column=1, sticky="w", padx=4)
        self.date_entry.set_date(date.fromisoformat(self.store.today))

        self._patch_calendar_popup()

        tx_btns = tk.Frame(tx_card, bg=CARD_WHITE)
        tx_btns.grid(row=2, column=2, sticky="e", padx=4)
        self.tx_save_btn = ttk.Button(tx_btns, text="Record Entry", style="Primary.TButton", command=self.save_transaction)
        self.tx_save_btn.pack(side="left", padx=(0, 4))
        ttk.Button(tx_btns, text="Reset", style="Ghost.TButton", command=self.reset_tx_form).pack(side="left")

        # Ledger Filter & Action Bar
        lbar = ttk.Frame(self.frame)
        lbar.pack(fill="x", pady=(12, 5))
        self.ledger_title = ttk.Label(lbar, text="Payment Transactions Ledger", font=FONT_BOLD)
        self.ledger_title.pack(side="left")

        ttk.Label(lbar, text="Search Ref:", font=FONT_BOLD).pack(side="left", padx=(14, 4))
        ttk.Entry(lbar, textvariable=self.search_ref_var, width=16).pack(side="left")
        self.search_ref_var.trace_add("write", lambda *_a: self.refresh_ledger())

        ttk.Label(lbar, text="Category:", font=FONT_BOLD).pack(side="left", padx=(8, 4))
        cf = ttk.Combobox(lbar, textvariable=self.cat_filter_var, values=["All Categories"] + list(REVENUE_CATEGORIES), state="readonly", width=15)
        cf.pack(side="left")
        cf.bind("<<ComboboxSelected>>", lambda _e: self.refresh_ledger())

        ttk.Button(lbar, text="Delete Entry", style="Danger.TButton", command=self.delete_transaction).pack(side="right")
        ttk.Button(lbar, text="Edit Selected", style="Secondary.TButton", command=self.edit_selected_tx).pack(side="right", padx=(0, 6))
        ttk.Button(lbar, text="Export Daily Summary", style="Ghost.TButton", command=self.export_daily_summary).pack(side="right", padx=(0, 6))

        self.ledger_table = make_table(
            self.frame,
            ("ID", "Date", "Category", "Reference", "Amount", "Status"),
            9,
            [70, 115, 150, 340, 140, 110],
        )
        self.ledger_table.bind("<Double-1>", lambda _e: self.edit_selected_tx())

    def _patch_calendar_popup(self):
        """Prevent DateEntry dropdown from closing when clicking month/year arrows repeatedly."""
        cal = self.date_entry._calendar
        top_cal = self.date_entry._top_cal
        orig_focus_out = getattr(
            self.date_entry,
            "_on_focus_out_cal",
            getattr(self.date_entry, "_on_focus_out", None),
        )

        def _keep_cal_focus(_event=None):
            if top_cal.winfo_viewable():
                cal.after_idle(cal.focus_force)

        def _safe_focus_out(event):
            if top_cal.winfo_viewable():
                x, y = top_cal.winfo_pointerxy()
                wx, wy = top_cal.winfo_rootx(), top_cal.winfo_rooty()
                ww, wh = top_cal.winfo_width(), top_cal.winfo_height()
                if wx <= x <= wx + ww and wy <= y <= wy + wh:
                    cal.after_idle(cal.focus_force)
                    return
            if callable(orig_focus_out):
                orig_focus_out(event)
            else:
                top_cal.withdraw()

        for btn_name in ("_l_month", "_r_month", "_l_year", "_r_year"):
            btn = getattr(cal, btn_name, None)
            if btn is not None:
                btn.configure(takefocus=False)
                btn.bind("<ButtonRelease-1>", _keep_cal_focus, add="+")

        cal.bind("<<CalendarMonthChanged>>", _keep_cal_focus, add="+")
        top_cal.bind("<FocusOut>", _safe_focus_out)

    def _kpi_card(self, parent, col, title, val, sub, accent, padx):
        outer = tk.Frame(parent, bg=CARD_WHITE, highlightbackground=BORDER_GREY, highlightthickness=1)
        outer.grid(row=0, column=col, sticky="nsew", padx=padx)
        tk.Frame(outer, bg=accent, width=4).pack(side="left", fill="y")
        body = tk.Frame(outer, bg=CARD_WHITE, padx=10, pady=7)
        body.pack(side="left", fill="both", expand=True)
        tk.Label(body, text=title, bg=CARD_WHITE, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        v_lbl = tk.Label(body, text=val, bg=CARD_WHITE, fg=HEADER_BG, font=("Segoe UI", 14, "bold"))
        v_lbl.pack(anchor="w")
        s_lbl = tk.Label(body, text=sub, bg=CARD_WHITE, fg=TEXT_MUTED, font=FONT_SMALL)
        s_lbl.pack(anchor="w")
        return v_lbl, s_lbl

    def shift_date(self, delta_days):
        try:
            cur = date.fromisoformat(self.summary_date_var.get().strip())
        except ValueError:
            cur = date.fromisoformat(self.store.today)
        self.summary_date_var.set(str(cur + timedelta(days=delta_days)))
        self.view_mode_var.set("Selected Date")
        self.refresh()

    def jump_today(self):
        self.summary_date_var.set(self.store.today)
        self.view_mode_var.set("Selected Date")
        self.refresh()

    def _find_product(self, pid):
        for p in self.__products_data["products"]:
            if p["id"] == pid:
                return p
        return None

    def _update_pos_preview(self):
        prod = self._find_product(parse_id(self.pos_product_var.get()))
        if not prod:
            self.pos_total_lbl.config(text="Subtotal: RM 0.00")
            return
        try:
            qty = int(self.pos_qty_var.get().strip())
            sub = max(0, qty) * float(prod["price"])
            self.pos_total_lbl.config(text=f"Subtotal: {money(sub)}  |  In Stock: {prod['stock']}")
        except ValueError:
            self.pos_total_lbl.config(text=f"Enter valid quantity  |  In Stock: {prod['stock']}")

    def record_retail_sale(self):
        prod = self._find_product(parse_id(self.pos_product_var.get()))
        if not prod:
            return self.show_warning("Please select a retail product.")
        try:
            qty = int(self.pos_qty_var.get().strip())
        except ValueError:
            return self.show_warning("Quantity must be a positive whole number.")
        if qty <= 0:
            return self.show_warning("Quantity must be at least 1.")
        if qty > prod["stock"]:
            return self.show_warning(f"Insufficient stock for {prod['name']} (Available: {prod['stock']}).")

        total = round(float(prod["price"]) * qty, 2)
        prod["stock"] -= qty
        self._save_products()

        self.store.add_payment("Retail Sales", total, f"POS: {qty}x {prod['name']}")
        self.pos_qty_var.set("1")
        self.show_info("Retail Sale Recorded", f"Sold {qty}x {prod['name']}\nTotal Paid: {money(total)}")
        self.on_refresh()

    def restock_selected_product(self):
        prod = self._find_product(parse_id(self.pos_product_var.get()))
        if not prod:
            return self.show_warning("Select a product to restock.")
        prod["stock"] += 10
        self._save_products()
        self.show_info("Restocked", f"Added +10 stock to {prod['name']} (New stock: {prod['stock']}).")
        self.refresh()

    def reset_tx_form(self):
        self.editing_tx_index = None
        self.tx_date_var.set(self.store.today)
        self.tx_cat_var.set("Retail Sales")
        self.tx_amount_var.set("10.00")
        self.tx_ref_var.set("")

    def edit_selected_tx(self):
        sel = self.ledger_table.selection()
        if not sel:
            return self.show_warning("Select a transaction row first.")
        idx = int(sel[0])
        if 0 <= idx < len(self.store.data["payments"]):
            tx = self.store.data["payments"][idx]
            self.editing_tx_index = idx
            self.tx_date_var.set(tx.get("date", self.store.today))
            self.tx_cat_var.set(tx.get("category", "Retail Sales"))
            self.tx_amount_var.set(f"{float(tx.get('amount', 0.0)):.2f}")
            self.tx_ref_var.set(tx.get("reference", ""))

    def save_transaction(self):
        day = self.tx_date_var.get().strip()
        cat = self.tx_cat_var.get()
        ref = self.tx_ref_var.get().strip()

        try:
            date.fromisoformat(day)
        except ValueError:
            return self.show_warning("Transaction date must use YYYY-MM-DD format.")
        try:
            amt = round(float(self.tx_amount_var.get().strip()), 2)
        except ValueError:
            return self.show_warning("Amount must be a valid number (negative allowed for refunds).")
        if not ref:
            return self.show_warning("Please enter a reference or description.")

        if self.editing_tx_index is not None:
            tx = self.store.data["payments"][self.editing_tx_index]
            tx["date"] = day
            tx["category"] = cat
            tx["amount"] = amt
            tx["reference"] = ref
            self.reset_tx_form()
            self.show_info("Updated", "Transaction record updated.")
        else:
            self.store.data["payments"].append({
                "date": day,
                "category": cat,
                "amount": amt,
                "reference": ref,
            })
            self.reset_tx_form()
            self.show_info("Recorded", f"Logged {cat} entry ({money(amt)}).")

        self.on_refresh()

    def delete_transaction(self):
        sel = self.ledger_table.selection()
        if not sel:
            return self.show_warning("Select a transaction row to delete.")
        idx = int(sel[0])
        if 0 <= idx < len(self.store.data["payments"]):
            tx = self.store.data["payments"][idx]
            if messagebox.askyesno("Delete Entry", f"Delete transaction #{idx + 1} ({tx['reference']} | {money(tx['amount'])})?"):
                self.store.data["payments"].pop(idx)
                if self.editing_tx_index == idx:
                    self.reset_tx_form()
                self.on_refresh()

    def _compute_category_totals(self):
        """Calculate category revenue totals and transaction counts for active date scope."""
        totals = {cat: 0.0 for cat in REVENUE_CATEGORIES}
        counts = {cat: 0 for cat in REVENUE_CATEGORIES}
        target_day = self.summary_date_var.get().strip()
        filter_by_date = self.view_mode_var.get() == "Selected Date"

        payments = self.store.data["payments"]
        i = 0
        while i < len(payments):
            tx = payments[i]
            if not filter_by_date or tx.get("date") == target_day:
                cat = tx.get("category", "Retail Sales")
                if cat in totals:
                    totals[cat] += float(tx.get("amount", 0.0))
                    counts[cat] += 1
            i += 1
        return totals, counts

    def export_daily_summary(self):
        """Export the categorized daily revenue summary and matching ledger rows to CSV."""
        scope_label = self.summary_date_var.get().strip() if self.view_mode_var.get() == "Selected Date" else "all_dates"
        totals, counts = self._compute_category_totals()
        grand_total = sum(totals.values())

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile=f"revenue_summary_{scope_label}.csv",
            title="Export Daily Revenue Summary",
        )
        if not filepath:
            return
        try:
            with open(filepath, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["Sports Centre Daily Revenue Summary", scope_label])
                writer.writerow([])
                writer.writerow(["Revenue Category", "Transactions", "Net Revenue (RM)"])
                for cat in REVENUE_CATEGORIES:
                    writer.writerow([cat, counts[cat], f"{totals[cat]:.2f}"])
                writer.writerow(["GRAND TOTAL", sum(counts.values()), f"{grand_total:.2f}"])
            self.show_info("Summary Exported", f"Daily revenue summary saved to:\n{filepath}")
        except OSError as exc:
            self.show_warning(f"Unable to save summary file:\n{exc}")

    def refresh_ledger(self):
        self.clear_table(self.ledger_table)
        target_day = self.summary_date_var.get().strip()
        filter_by_date = self.view_mode_var.get() == "Selected Date"
        cfilter = self.cat_filter_var.get()
        kw = self.search_ref_var.get().strip().lower()

        shown = 0
        for idx in range(len(self.store.data["payments"]) - 1, -1, -1):
            tx = self.store.data["payments"][idx]
            if filter_by_date and tx.get("date") != target_day:
                continue
            if cfilter != "All Categories" and tx.get("category") != cfilter:
                continue
            if kw and kw not in str(tx.get("reference", "")).lower():
                continue

            tag = "even" if shown % 2 == 0 else "odd"
            status = classify_amount_status(tx.get("amount", 0.0))
            self.ledger_table.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    idx + 1,
                    tx.get("date", "-"),
                    tx.get("category", "-"),
                    tx.get("reference", "-"),
                    money(tx.get("amount", 0.0)),
                    status,
                ),
                tags=(tag,),
            )
            shown += 1

        scope_txt = target_day if filter_by_date else "All Dates"
        self.ledger_title.config(text=f"Payment Transactions ({scope_txt} • {shown} entries)")

    def refresh(self):
        prod_opts = [f"{p['id']} - {p['name']} ({money(p['price'])})" for p in self.__products_data["products"]]
        set_choices(self.pos_box, prod_opts)
        self._update_pos_preview()

        totals, counts = self._compute_category_totals()
        grand_total = sum(totals.values())
        total_tx = sum(counts.values())

        self.kpi_court[0].config(text=money(totals["Court Rental"]))
        self.kpi_court[1].config(text=f"{counts['Court Rental']} transactions")

        self.kpi_coach[0].config(text=money(totals["Coaching"]))
        self.kpi_coach[1].config(text=f"{counts['Coaching']} transactions")

        self.kpi_retail[0].config(text=money(totals["Retail Sales"]))
        self.kpi_retail[1].config(text=f"{counts['Retail Sales']} transactions")

        self.kpi_member[0].config(text=money(totals["Membership"]))
        self.kpi_member[1].config(text=f"{counts['Membership']} transactions")

        self.kpi_total[0].config(text=money(grand_total))
        self.kpi_total[1].config(text=f"{total_tx} total entries")

        self.refresh_ledger()
