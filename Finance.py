# Billing, Payments & Finance Module: generate daily revenue summaries
# separating court rentals, coaching, retail sales, and membership fees.
# YONG ZHENG HANG

import tkinter as tk
from tkinter import messagebox, ttk

from Utils import Tab


class FinanceTab(Tab):
    def __init__(self, notebook, store, on_refresh) -> None:
        self.store = store
        self.on_refresh = on_refresh

        self.frame = ttk.Frame(notebook, padding=18)
        notebook.add(self.frame, text="  Court Booking")

        self.build_ui()

    def build_ui(self):
        pass

    def refresh(self):
        pass
