import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox

import database as db
import utils

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

NAV = [
    ("📊", "Tableau de bord", "dashboard"),
    ("💸", "Transactions", "transactions"),
    ("🏦", "Comptes", "accounts"),
    ("📁", "Catégories", "categories"),
    ("🎯", "Budgets", "budgets"),
    ("🏆", "Objectifs", "goals"),
    ("📈", "Rapports", "reports"),
    ("⚙️", "Paramètres", "settings"),
]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Budget Familial")
        self.geometry("1280x820")
        self.minsize(1000, 640)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=230, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_rowconfigure(len(NAV) + 3, weight=1)

        logo = ctk.CTkLabel(self.sidebar, text="💰 Budget\nFamilial",
                            font=ctk.CTkFont(size=20, weight="bold"))
        logo.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.nav_buttons = {}
        for i, (icon, label, key) in enumerate(NAV):
            btn = ctk.CTkButton(self.sidebar, text=f"  {icon}  {label}",
                                anchor="w", height=40, corner_radius=8,
                                fg_color="transparent", hover_color=("#DCE6F1", "#1F2937"),
                                text_color=("gray10", "gray90"),
                                command=lambda k=key: self.show(k))
            btn.grid(row=i + 1, column=0, padx=12, pady=3, sticky="ew")
            self.nav_buttons[key] = btn

        # Balance card at bottom
        self.balance_label = ctk.CTkLabel(self.sidebar, text="", font=ctk.CTkFont(size=13))
        self.balance_label.grid(row=len(NAV) + 2, column=0, padx=20, pady=(10, 5))
        self._update_balance()

        theme_btn = ctk.CTkButton(self.sidebar, text="🌙 / ☀️ Thème",
                                 height=32, corner_radius=8,
                                 fg_color="transparent", hover_color=("#DCE6F1", "#1F2937"),
                                 command=self._toggle_theme)
        theme_btn.grid(row=len(NAV) + 4, column=0, padx=12, pady=(5, 20), sticky="ew")

        # Content area
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.current = None
        self.show("dashboard")

        # Check for updates in background
        try:
            import updater
            updater.check_for_updates(lambda res: self.after(0, lambda: self._on_update_result(res)))
        except Exception:
            pass

    def _update_balance(self):
        bal = db.total_balance()
        self.balance_label.configure(text=f"Solde total\n{utils.money(bal)}")

    def _toggle_theme(self):
        mode = ctk.get_appearance_mode()
        ctk.set_appearance_mode("light" if mode == "Dark" else "dark")

    def _hide_pages(self):
        for w in self.content.winfo_children():
            w.grid_remove()

    def show(self, key):
        # highlight nav
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=("#3B82F6", "#2563EB"), text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("gray10", "gray90"))

        self._hide_pages()
        # lazy import pages
        if key not in self.pages or not self.pages[key].winfo_exists():
            self.pages[key] = self._build_page(key)
        page = self.pages[key]
        page.grid(row=0, column=0, sticky="nsew")
        if hasattr(page, "refresh"):
            page.refresh()
        self.current = key
        self._update_balance()

    def _build_page(self, key):
        if key == "dashboard":
            from .dashboard import DashboardPage
            return DashboardPage(self.content, self)
        if key == "transactions":
            from .transactions import TransactionsPage
            return TransactionsPage(self.content, self)
        if key == "accounts":
            from .accounts import AccountsPage
            return AccountsPage(self.content, self)
        if key == "categories":
            from .categories import CategoriesPage
            return CategoriesPage(self.content, self)
        if key == "budgets":
            from .budgets import BudgetsPage
            return BudgetsPage(self.content, self)
        if key == "goals":
            from .goals import GoalsPage
            return GoalsPage(self.content, self)
        if key == "reports":
            from .reports import ReportsPage
            return ReportsPage(self.content, self)
        if key == "settings":
            from .settings import SettingsPage
            return SettingsPage(self.content, self)
        # fallback
        f = ctk.CTkFrame(self.content)
        ctk.CTkLabel(f, text="Page inconnue").pack()
        return f

    def refresh_current(self):
        if self.current and self.pages.get(self.current) and self.pages[self.current].winfo_exists():
            p = self.pages[self.current]
            if hasattr(p, "refresh"):
                p.refresh()
        self._update_balance()

    def _on_update_result(self, res):
        if not res:
            return
        try:
            from .update_dialog import UpdateDialog
            UpdateDialog(self, res)
        except Exception:
            pass
