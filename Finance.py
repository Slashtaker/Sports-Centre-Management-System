# Billing, Payments & Finance Module: generate daily revenue summaries
# separating court rentals, coaching, retail sales, and membership fees.
# YONG ZHENG HANG

import tkinter as tk
from tkinter import messagebox, ttk

from Utils import DATA_FILE, FONT_TITLE, Tab, load_json


class FinanceTab(Tab):
    def __init__(self, notebook, store, on_refresh) -> None:
        self.store = store
        self.on_refresh = on_refresh

        self.frame = ttk.Frame(notebook, padding=18)
        notebook.add(self.frame, text="  Billing")

        self.build_ui()

    def build_ui(self):
        read_json = load_json(DATA_FILE, lambda: {"products": []})
        products = [i["name"] for i in read_json["products"]]
        ttk.Label(self.frame, text="Finance module", font=FONT_TITLE).pack(anchor="w", pady=(0, 10))


        product = ttk.Combobox(self.frame, values=products, state="readonly")
        product.current(0)
        product.pack(anchor="w", pady=(0, 10))

    def get_total_booking(self) -> int:
        total = 0
        read_json = load_json(DATA_FILE, lambda: {"bookings": []})
        for booking in read_json["bookings"]:
            total += booking["paid"]

        return total


    def refresh(self):
        pass
