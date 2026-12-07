# Billing, Payments & Finance Module: generate daily revenue summaries
# separating court rentals, coaching, retail sales, and membership fees.
# YONG ZHENG HANG

import tkinter as tk
from tkinter import messagebox, ttk

from Utils import FONT_TITLE, FONT_BODY, SKY_PRIMARY, Tab, money



class FinanceTab(Tab):
    def __init__(self, notebook, store, on_refresh) -> None:
        self.store = store
        self.on_refresh = on_refresh

        self.frame = ttk.Frame(notebook, padding=18)

        self.product = None
        self.product_price = 0

        notebook.add(self.frame, text="  Billing")

        self.build_ui()

    def build_ui(self):
        read_json = self.store.data
        self.products = [i["name"] for i in read_json["products"]]
        self.product_prices = [i["price"] for i in read_json["products"]]



        ttk.Label(self.frame, text="Finance module", font=FONT_TITLE).pack(anchor="w", pady=(0, 10))

        products = ttk.LabelFrame(self.frame, text="Products")
        products.pack(anchor="w", pady=(0, 10))

        self.product_dropbox = self.add_dropbox(products, self.products, 0, 0)
        self.price_label = ttk.Label(products, text="RM 0", style="Card.TLabel", font=("Segoe UI", 12, "bold"), foreground=SKY_PRIMARY)
        self.price_label.grid(row=0, column=1, sticky="w", padx=10)
        self.product_button = ttk.Button(products, text="Add", command=self.on_add_product)
        self.product_button.grid(row=0, column=2, sticky="w", padx=10)
        self.product_price_total = ttk.Label(products, text="Total: RM 0", style="Card.TLabel", font=("Segoe UI", 12, "bold"), foreground=SKY_PRIMARY)
        self.product_price_total.grid(row=1, column=0, sticky="w", padx=10)

    def add_dropbox(self, parent, values: list[str], col, row) -> ttk.Combobox:
        dropbox = ttk.Combobox(parent, values=values, state="readonly")
        dropbox.current(0)
        dropbox.grid(column=col, row=row, sticky="w", padx=10, pady=(0, 10))

        dropbox.bind("<<ComboboxSelected>>", self.on_dropbox_select)

        return dropbox

    def on_dropbox_select(self, event=None):
        product = self.product_dropbox.get()
        self.product_price = self.product_prices[self.products.index(product)]
        self.price_label.config(text=f"{money(self.product_price)}")

    def on_add_product(self):
        product = self.product_dropbox.get()


    def get_total_booking(self) -> int:
        return sum(booking["paid"] for booking in self.store.data["bookings"])


    def refresh(self):
        pass
