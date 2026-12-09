# Billing, Payments & Finance Module: generate daily revenue summaries
# separating court rentals, coaching, retail sales, and membership fees.
# YONG ZHENG HANG

import tkinter as tk
from datetime import date
from tkinter import ttk

from tkcalendar import DateEntry

from Utils import (
    BORDER_GREY,
    CARD_WHITE,
    FONT_BODY,
    FONT_BOLD,
    FONT_TITLE,
    REPORT_DIR,
    SKY_PRIMARY,
    TEXT_MAIN,
    Tab,
    make_table,
    money,
    set_choices,
)

# A tuple is used because these four categories never change while the app runs.
CATEGORIES = ("Court Rental", "Coaching", "Retail", "Membership")
# A set makes the "is this a known category?" check quick and clear.
KNOWN_CATEGORIES = set(CATEGORIES)
PAYMENT_METHODS = ("Cash", "Card", "E-wallet")


# ------------------------------------------------------------------ helper functions


def is_valid_date(text):
    """Return True only when text is a real date written as YYYY-MM-DD."""
    try:
        date.fromisoformat(text)
        return True
    except (ValueError, TypeError):
        return False


def parse_choice(text):
    """Get the leading id from "1 - Mineral Water (RM 2.00, 50 left)".

    String processing: split at " - ", remove stray spaces, then convert.
    Returns None instead of crashing when the text has no number at the front.
    """
    try:
        return int(text.split(" - ")[0].strip())
    except (ValueError, AttributeError):
        return None


def find_product(products, product_id):
    """Linear search for a product dictionary; return None when not found.

    A while loop walks through the list one index at a time.
    """
    index = 0
    while index < len(products):
        if products[index]["id"] == product_id:
            return products[index]
        index += 1
    return None


class FinanceTab(Tab):
    """Billing tab built on the shared Tab base class.

    Inherits the frame/store/callback, the tab title helper and the shared
    table and pop-up helpers; overrides refresh() for billing data.
    """

    def __init__(self, notebook, store, on_refresh):
        super().__init__(notebook, store, on_refresh, title="  Billing & Finance")

        # Encapsulation: the cart is private and is only changed through methods.
        self.__cart = []  # each item is a (product id, quantity) tuple

        self.product = None
        self.product_price = 0.0
        self.qty_var = tk.StringVar(value="1")
        self.report_date = tk.StringVar(value=store.today)
        self.products = []
        self.category_labels = {}

        self.ensure_data_keys()
        self.build_ui()

    @property
    def cart(self):
        """Read-only copy of the cart, so outside code cannot edit it directly."""
        return list(self.__cart)

    # ------------------------------------------------------------------ setup

    def ensure_data_keys(self):
        """Add the keys this module needs if another module has not made them yet."""
        data = self.store.data
        # All demo data now lives in make_demo_data() / sports_centre_data.json.
        # These two keys only need to exist for older JSON files.
        if "products" not in data:
            data["products"] = []
        if "payments" not in data:
            data["payments"] = []

    def build_ui(self):
        ttk.Label(self.frame, text="Billing, Payments & Finance", font=FONT_TITLE).pack(
            anchor="w", pady=(0, 10)
        )

        # A small notebook keeps the two jobs of this module tidy and easy to find.
        inner = ttk.Notebook(self.frame)
        inner.pack(fill="both", expand=True)

        pos_page = ttk.Frame(inner, padding=12)
        summary_page = ttk.Frame(inner, padding=12)
        inner.add(pos_page, text="Retail point of sale")
        inner.add(summary_page, text="Daily revenue summary")

        self.build_pos(pos_page)
        self.build_summary(summary_page)

    def build_pos(self, parent):
        """Widgets for adding products to a cart and charging the customer."""
        ttk.Label(
            parent,
            text="Choose a product, set the quantity, then add it to the cart.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        form = ttk.LabelFrame(parent, text="Retail sale", padding=10)
        form.pack(fill="x", pady=(0, 8))
        ttk.Label(form, text="Product", style="Card.TLabel").grid(
            row=0, column=0, sticky="w", padx=6
        )
        ttk.Label(form, text="Quantity", style="Card.TLabel").grid(
            row=0, column=1, sticky="w", padx=6
        )

        self.product_dropbox = self.add_dropbox(form, [], 0, 1)
        ttk.Entry(form, textvariable=self.qty_var, width=6).grid(
            row=1, column=1, padx=6
        )
        ttk.Button(
            form,
            text="Add to cart",
            style="Primary.TButton",
            command=self.on_add_product,
        ).grid(row=1, column=2, padx=6)

        self.price_label = ttk.Label(
            form,
            text="Price: " + money(0),
            style="Card.TLabel",
            font=FONT_BOLD,
            foreground=SKY_PRIMARY,
        )
        self.price_label.grid(row=1, column=3, sticky="w", padx=14)

        cart_head = ttk.Frame(parent)
        cart_head.pack(fill="x", pady=(4, 3))
        ttk.Label(cart_head, text="Cart", font=FONT_BOLD).pack(side="left")
        ttk.Button(
            cart_head,
            text="Remove selected item",
            style="Danger.TButton",
            command=self.remove_from_cart,
        ).pack(side="right")

        self.cart_table = make_table(
            parent, ("Item", "Qty", "Amount"), 6, [250, 80, 130]
        )
        self.product_price_total = ttk.Label(
            parent,
            text="Total: " + money(0),
            font=("Segoe UI", 12, "bold"),
            foreground=SKY_PRIMARY,
        )
        self.product_price_total.pack(anchor="w", pady=(6, 6))

        checkout = ttk.LabelFrame(parent, text="Checkout", padding=10)
        checkout.pack(fill="x", pady=(4, 0))
        ttk.Label(checkout, text="Customer", style="Card.TLabel").grid(
            row=0, column=0, sticky="w", padx=6
        )
        ttk.Label(checkout, text="Payment method", style="Card.TLabel").grid(
            row=0, column=1, sticky="w", padx=6
        )

        self.customer_box = ttk.Combobox(
            checkout, values=[], state="readonly", width=26
        )
        self.customer_box.grid(row=1, column=0, padx=6)
        self.method_box = ttk.Combobox(
            checkout, values=PAYMENT_METHODS, state="readonly", width=12
        )
        self.method_box.grid(row=1, column=1, padx=6)
        self.method_box.current(0)
        ttk.Button(
            checkout,
            text="Charge and show receipt",
            style="Primary.TButton",
            command=self.checkout,
        ).grid(row=1, column=2, padx=12)

    def build_summary(self, parent):
        """Widgets for the daily revenue summary and its text report."""
        ttk.Label(
            parent,
            text="Pick a date to see where that day's money came from.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        top = ttk.Frame(parent)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Date (YYYY-MM-DD):").pack(side="left")
        self.report_date_entry = DateEntry(
            top,
            textvariable=self.report_date,
            width=13,
            date_pattern="yyyy-mm-dd",
            state="readonly",
            background=SKY_PRIMARY,
            foreground="white",
            borderwidth=1,
        )
        self.report_date_entry.set_date(date.fromisoformat(self.store.today))
        self.report_date_entry.pack(side="left", padx=6)
        self.report_date_entry.bind(
            "<<DateEntrySelected>>", lambda _e: self.on_show_summary()
        )
        ttk.Button(
            top,
            text="Show summary",
            style="Primary.TButton",
            command=self.on_show_summary,
        ).pack(side="left")

        box = ttk.LabelFrame(parent, text="Revenue by category", padding=10)
        box.pack(fill="x", pady=(0, 8))
        for row, category in enumerate(CATEGORIES):
            ttk.Label(box, text=category, width=18).grid(
                row=row, column=0, sticky="w", padx=6
            )
            label = ttk.Label(
                box, text=money(0), font=FONT_BOLD, foreground=SKY_PRIMARY
            )
            label.grid(row=row, column=1, sticky="w", padx=6)
            # A dictionary lets us update a label just by knowing its category.
            self.category_labels[category] = label

        self.booking_label = ttk.Label(
            box, text="Court rental from bookings: " + money(0), style="Muted.TLabel"
        )
        self.booking_label.grid(
            row=len(CATEGORIES), column=0, columnspan=2, sticky="w", padx=6, pady=(6, 0)
        )
        self.grand_label = ttk.Label(
            box, text="", font=FONT_TITLE, foreground=SKY_PRIMARY
        )
        self.grand_label.grid(
            row=len(CATEGORIES) + 1,
            column=0,
            columnspan=2,
            sticky="w",
            padx=6,
            pady=(6, 0),
        )

        ttk.Label(parent, text="Payments recorded on this date", font=FONT_BOLD).pack(
            anchor="w", pady=(4, 3)
        )
        self.payment_table = make_table(
            parent, ("Date", "Category", "Reference", "Amount"), 6, [110, 130, 300, 110]
        )

        report_bar = ttk.Frame(parent)
        report_bar.pack(fill="x", pady=(8, 4))
        ttk.Label(report_bar, text="Text report:").pack(side="left")
        ttk.Button(
            report_bar, text="Export report (.txt)", command=self.export_report
        ).pack(side="left", padx=8)
        ttk.Button(
            report_bar, text="Load report (.txt)", command=self.load_report
        ).pack(side="left")

        preview_box = ttk.Frame(parent)
        preview_box.pack(fill="x")
        self.report_preview = tk.Text(
            preview_box,
            height=5,
            wrap="word",
            bg=CARD_WHITE,
            fg=TEXT_MAIN,
            font=FONT_BODY,
            highlightbackground=BORDER_GREY,
            highlightthickness=1,
        )
        self.report_preview.pack(side="left", fill="x", expand=True)
        scroll = ttk.Scrollbar(
            preview_box, orient="vertical", command=self.report_preview.yview
        )
        scroll.pack(side="right", fill="y")
        self.report_preview.configure(yscrollcommand=scroll.set)

    def add_dropbox(self, parent, values: list[str], col, row) -> ttk.Combobox:
        """Make a read-only product dropdown and react when the choice changes."""
        dropbox = ttk.Combobox(parent, values=values, state="readonly", width=40)
        dropbox.grid(column=col, row=row, sticky="w", padx=6)
        dropbox.bind("<<ComboboxSelected>>", self.on_dropbox_select)
        return dropbox

    # ------------------------------------------------------------------ point of sale

    def product_choices(self):
        """Turn product dictionaries into readable dropdown strings."""
        choices = []
        for product in self.products:
            choices.append(
                f"{product['id']} - {product['name']} "
                f"({money(product['price'])}, {product['stock']} left)"
            )
        return choices

    def find_selected_product(self):
        """Find the product shown in the dropdown, or None if it is invalid."""
        product_id = parse_choice(self.product_dropbox.get())
        if product_id is None:
            return None
        return find_product(self.products, product_id)

    def on_dropbox_select(self, event=None):
        """Show the unit price of the product the user picked."""
        product = self.find_selected_product()
        if product is None:
            return
        self.product = product
        self.product_price = product["price"]
        self.price_label.config(text="Price: " + money(self.product_price))

    def on_add_product(self):
        """Validate the quantity and stock, then add one line to the cart."""
        product = self.find_selected_product()
        if product is None:
            return self.show_warning("Choose a product from the list first.")

        try:
            quantity = int(self.qty_var.get())
        except ValueError:
            return self.show_warning("Quantity must be a whole number.")
        if quantity < 1:
            return self.show_warning("Quantity must be at least 1.")

        # A set collects the ids already in the cart for a quick duplicate check.
        cart_ids = set()
        for item in self.__cart:
            cart_ids.add(item[0])
        if product["id"] in cart_ids:
            return self.show_warning("That product is already in the cart. Remove it first.")
        if quantity > product["stock"]:
            return self.show_warning("Not enough " + product["name"] + " in stock.")

        self.__cart.append((product["id"], quantity))
        self.refresh_cart()

    def remove_from_cart(self):
        """Remove the highlighted cart line completely."""
        selected = self.cart_table.selection()
        if not selected:
            return self.show_warning("Select an item in the cart first.")

        product_id = parse_choice(selected[0])
        index = 0
        while index < len(self.__cart):  # while loop: search by position
            if self.__cart[index][0] == product_id:
                del self.__cart[index]
                break
            index += 1
        self.refresh_cart()

    def checkout(self):
        """Charge the cart, update stock, show a receipt and save a Retail payment."""
        if not self.cart:
            return self.show_warning("Add at least one product first.")

        # A match statement keeps the payment-method choices readable.
        method = self.method_box.get()
        match method:
            case "Cash":
                note = "cash"
            case "Card":
                note = "card"
            case "E-wallet":
                note = "e-wallet"
            case _:
                return self.show_warning("Choose Cash, Card or E-wallet.")

        customer_id = parse_choice(self.customer_box.get())
        customer_name = self.store.member_name(
            customer_id if customer_id is not None else 0
        )

        cart_products = []
        for product_id, quantity in self.__cart:
            product = find_product(self.products, product_id)
            if product is None:
                return self.show_warning("A product in the cart is no longer available.")
            if quantity > product["stock"]:
                return self.show_warning("Not enough " + product["name"] + " in stock.")
            cart_products.append((product, quantity))

        total = 0.0
        lines = []
        for product, quantity in cart_products:
            amount = product["price"] * quantity
            total += amount
            lines.append(f"{product['name']} x {quantity}   {money(amount)}")
        for product, quantity in cart_products:
            product["stock"] -= quantity
        self.store.add_payment("Retail", total, f"POS sale - {customer_name} ({note})")
        self.__cart.clear()

        receipt = [
            "SPORTS CENTRE - RETAIL RECEIPT",
            self.store.today,
            f"Customer: {customer_name}",
            f"Payment: {method}",
            "-" * 32,
        ]
        receipt.extend(lines)
        receipt.extend(["-" * 32, "TOTAL: " + money(total), "Thank you!"])
        self.show_info("Receipt", "\n".join(receipt))
        self.on_refresh()  # saves the data and refreshes every tab

    def refresh_cart(self):
        """Rebuild the product dropdown, cart table and running total."""
        self.products = self.store.data["products"]
        choices = self.product_choices()
        if not choices:
            choices = ["No products available"]
        set_choices(self.product_dropbox, choices)
        self.on_dropbox_select()

        self.clear_table(self.cart_table)

        total = 0.0
        for index, item in enumerate(self.__cart):
            product = find_product(self.products, item[0])
            if product is None:
                continue
            amount = product["price"] * item[1]
            total += amount
            tag = "even" if index % 2 == 0 else "odd"
            self.cart_table.insert(
                "",
                "end",
                iid=str(item[0]),
                values=(product["name"], item[1], money(amount)),
                tags=(tag,),
            )

        self.product_price_total.config(text="Total: " + money(total))
        set_choices(self.customer_box, self.store.member_choices())

    # ------------------------------------------------------------------ revenue summary

    def get_total_booking(self, day=None):
        """Sum booking payments (all dates, or one date when given)."""
        total = 0.0
        for booking in self.store.data["bookings"]:
            if day is None or booking["date"] == day:
                total += booking["paid"]
        return total

    def summarise(self, day):
        """Return (category totals, payment rows) for one day.

        totals is a dictionary; each row of the result is a tuple.
        Unknown categories are grouped under "Other" so no money is lost.
        """
        totals = {}
        for category in CATEGORIES:
            totals[category] = 0.0
        totals["Other"] = 0.0

        rows = []
        for payment in self.store.data["payments"]:
            if payment["date"] != day:
                continue
            category = payment["category"]
            # Older records used "Membership Fee"; treat it as "Membership".
            aliases = {"Membership Fee": "Membership", "Retail Sales": "Retail"}
            key = aliases.get(category, category)
            if key not in KNOWN_CATEGORIES:
                key = "Other"
            totals[key] += payment["amount"]
            rows.append(
                (payment["date"], category, payment["reference"], payment["amount"])
            )
        return totals, rows

    def on_show_summary(self):
        """Only the button warns about a bad date; background refreshes stay quiet."""
        if not is_valid_date(self.report_date.get().strip()):
            return self.show_warning("Enter the date as YYYY-MM-DD.")
        self.refresh_summary()


    def refresh_summary(self):
        """Fill in the four category totals, the grand total and the payment table."""
        day = self.report_date.get().strip()

        self.clear_table(self.payment_table)

        if not is_valid_date(day):
            for category in CATEGORIES:
                self.category_labels[category].config(text=money(0))
            self.booking_label.config(text="Court rental from bookings: " + money(0))
            self.grand_label.config(text="")
            return

        totals, rows = self.summarise(day)
        for index, values in enumerate(rows):
            tag = "even" if index % 2 == 0 else "odd"
            self.payment_table.insert("", "end", values=values, tags=(tag,))

        for category in CATEGORIES:
            self.category_labels[category].config(text=money(totals[category]))
        self.booking_label.config(
            text="Court rental from bookings: " + money(self.get_total_booking(day))
        )
        self.grand_label.config(
            text=f"Grand total for {day}: {money(sum(totals.values()))}"
        )

    # ------------------------------------------------------------------ text report (file I/O)

    def build_report_text(self, day):
        """Build the report as one string using f-strings and join()."""
        totals, rows = self.summarise(day)
        lines = [f"DAILY REVENUE SUMMARY - {day}", "=" * 46]
        for category in CATEGORIES:
            lines.append(f"{category:<16} {money(totals[category])}")
        lines.append("-" * 46)
        lines.append(f"{'Grand total':<16} {money(sum(totals.values()))}")
        lines.append(f"Bookings on this date: {money(self.get_total_booking(day))}")
        lines.append(f"Payments recorded: {len(rows)}")
        return "\n".join(lines)

    def report_filename(self, day):
        return f"revenue_report_{day}.txt"

    def export_report(self):
        """Write the selected day's report to a text file."""
        day = self.report_date.get().strip()
        if not is_valid_date(day):
            return self.show_warning("Enter a valid date before exporting the report.")

        filename = self.report_filename(day)
        try:
            with open(REPORT_DIR / filename, "w", encoding="utf-8") as file:
                file.write(self.build_report_text(day))
        except OSError as error:
            return self.show_warning("Could not write the report file:\n" + str(error))
        self.show_info("Report saved", "Daily report saved to:\n" + str(REPORT_DIR / filename))

    def load_report(self):
        """Read a previously exported report back into the preview box."""
        day = self.report_date.get().strip()
        if not is_valid_date(day):
            return self.show_warning("Enter a valid date before loading the report.")

        filename = self.report_filename(day)
        try:
            with open(REPORT_DIR / filename, "r", encoding="utf-8") as file:
                text = file.read()
        except OSError as error:
            return self.show_warning("Could not read the report file:\n" + str(error))

        self.report_preview.delete("1.0", tk.END)
        self.report_preview.insert(tk.END, text)

    # ------------------------------------------------------------------ refresh hook

    def refresh(self):
        """Override Tab.refresh(): called after any data change."""
        self.refresh_cart()
        self.refresh_summary()
