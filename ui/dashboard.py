import customtkinter as ctk
import tkinter as tk
from datetime import date
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import database as db
import utils

MONTHS_FR = ["", "Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin",
             "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."]


def _is_dark():
    return ctk.get_appearance_mode() == "Dark"


def _card(parent, title, value, color, icon=""):
    f = ctk.CTkFrame(parent, corner_radius=12)
    f.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(f, text=f"{icon}  {title}", font=ctk.CTkFont(size=12),
                 text_color="gray").grid(row=0, column=0, padx=14, pady=(12, 2), sticky="w")
    lbl = ctk.CTkLabel(f, text=value, font=ctk.CTkFont(size=22, weight="bold"),
                       text_color=color)
    lbl.grid(row=1, column=0, padx=14, pady=(2, 12), sticky="w")
    return f, lbl


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, columnspan=4, padx=10, pady=(5, 10), sticky="ew")
        title_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(title_frame, text="Tableau de bord", font=ctk.CTkFont(size=24, weight="bold"))\
            .grid(row=0, column=0, sticky="w")
        ctk.CTkButton(title_frame, text="🧙 Assistant fin de mois", fg_color="#8B5CF6",
                      command=self._wizard).grid(row=0, column=1, sticky="e")

        # Cards
        self.cards = {}
        card_defs = [
            ("Solde total", "total", "#3B82F6", "🏦"),
            ("Revenus (mois)", "inc", "#10B981", "📈"),
            ("Dépenses (mois)", "exp", "#EF4444", "📉"),
            ("Épargne nette", "net", "#8B5CF6", "💎"),
        ]
        for i, (title, key, color, icon) in enumerate(card_defs):
            f, lbl = _card(self, title, "...", color, icon)
            f.grid(row=1, column=i, padx=6, pady=6, sticky="nsew")
            self.cards[key] = lbl

        # Charts row
        charts = ctk.CTkFrame(self, fg_color="transparent")
        charts.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=6, pady=6)
        charts.grid_columnconfigure(0, weight=3)
        charts.grid_columnconfigure(1, weight=2)
        charts.grid_rowconfigure(0, weight=1)

        self.bar_frame = ctk.CTkFrame(charts, corner_radius=12)
        self.bar_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.pie_frame = ctk.CTkFrame(charts, corner_radius=12)
        self.pie_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        ctk.CTkLabel(self.bar_frame, text="Revenus vs Dépenses (6 mois)",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(10, 0))
        ctk.CTkLabel(self.pie_frame, text="Dépenses par catégorie (mois)",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(10, 0))

        self.bar_container = ctk.CTkFrame(self.bar_frame, fg_color="transparent")
        self.bar_container.pack(fill="both", expand=True, padx=8, pady=8)
        self.pie_container = ctk.CTkFrame(self.pie_frame, fg_color="transparent")
        self.pie_container.pack(fill="both", expand=True, padx=8, pady=8)

        # Recent transactions
        rec = ctk.CTkFrame(self, corner_radius=12)
        rec.grid(row=3, column=0, columnspan=4, sticky="nsew", padx=6, pady=(6, 0))
        rec.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        ctk.CTkLabel(rec, text="Dernières transactions", font=ctk.CTkFont(size=14, weight="bold"))\
            .grid(row=0, column=0, padx=14, pady=(10, 6), sticky="w")
        self.rec_frame = ctk.CTkFrame(rec, fg_color="transparent")
        self.rec_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.rec_frame.grid_columnconfigure(0, weight=1)

    def _wizard(self):
        from .wizard import MonthEndWizard
        MonthEndWizard(self, self.app)

    def refresh(self):
        m = utils.month_now()
        start = m + "-01"
        # last day of month
        y, mo = m.split("-")
        import calendar
        last = calendar.monthrange(int(y), int(mo))[1]
        end = f"{m}-{last:02d}"
        inc, exp = db.income_expense_totals(start, end)
        bal = db.total_balance()
        self.cards["total"].configure(text=utils.money(bal))
        self.cards["inc"].configure(text=utils.money(inc))
        self.cards["exp"].configure(text=utils.money(exp))
        self.cards["net"].configure(text=utils.money(inc - exp))

        self._draw_bar()
        self._draw_pie(start, end)
        self._draw_recent()

    def _draw_bar(self):
        for w in self.bar_container.winfo_children():
            w.destroy()
        dark = _is_dark()
        bg = "#1F2937" if dark else "#FFFFFF"
        fig = Figure(figsize=(6, 3.2), dpi=90)
        fig.patch.set_facecolor(bg)
        ax = fig.add_subplot(111)
        ax.set_facecolor(bg)
        txt = "#E5E7EB" if dark else "#111827"
        ax.tick_params(colors=txt, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#4B5563" if dark else "#D1D5DB")

        data = db.monthly_totals(6)
        labels = [MONTHS_FR[int(d["m"].split("-")[1])] for d in data]
        incs = [d["income"] or 0 for d in data]
        exps = [d["expense"] or 0 for d in data]
        x = range(len(labels))
        w = 0.38
        ax.bar([i - w / 2 for i in x], incs, w, label="Revenus", color="#10B981")
        ax.bar([i + w / 2 for i in x], exps, w, label="Dépenses", color="#EF4444")
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels, rotation=0)
        ax.legend(fontsize=8, facecolor=bg, edgecolor="none", labelcolor=txt)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.bar_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_pie(self, start, end):
        for w in self.pie_container.winfo_children():
            w.destroy()
        dark = _is_dark()
        bg = "#1F2937" if dark else "#FFFFFF"
        fig = Figure(figsize=(4, 3.2), dpi=90)
        fig.patch.set_facecolor(bg)
        ax = fig.add_subplot(111)
        ax.set_facecolor(bg)

        data = db.spending_by_category(start, end)
        data = [d for d in data if (d["total"] or 0) > 0]
        if not data:
            ax.text(0.5, 0.5, "Aucune dépense", ha="center", va="center", color="#9CA3AF")
            ax.axis("off")
        else:
            labels = [d['name'] for d in data]
            vals = [d["total"] for d in data]
            colors = [d["color"] for d in data]
            ax.pie(vals, labels=None, colors=colors, autopct="%1.0f%%", startangle=90,
                   textprops={"color": "#E5E7EB" if dark else "#111827", "fontsize": 8})
            ax.legend(labels, loc="center left", bbox_to_anchor=(1, 0.5), fontsize=7,
                      facecolor=bg, edgecolor="none", labelcolor=("#E5E7EB" if dark else "#111827"))
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.pie_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _draw_recent(self):
        for w in self.rec_frame.winfo_children():
            w.destroy()
        rows = db.list_transactions(limit=6)
        if not rows:
            ctk.CTkLabel(self.rec_frame, text="Aucune transaction.", text_color="gray").pack(pady=10)
            return
        for i, t in enumerate(rows):
            f = ctk.CTkFrame(self.rec_frame, fg_color="transparent")
            f.grid(row=i, column=0, sticky="ew", pady=2)
            f.grid_columnconfigure(1, weight=1)
            icon = t.get("category_icon") or ("💰" if t["type"] == "income" else "💸")
            ctk.CTkLabel(f, text=icon, width=30).grid(row=0, column=0, padx=(0, 6))
            desc = t.get("description") or t.get("payee") or t.get("category_name") or "—"
            ctk.CTkLabel(f, text=desc, anchor="w").grid(row=0, column=1, sticky="w")
            ctk.CTkLabel(f, text=t["date"], text_color="gray", width=90).grid(row=0, column=2, padx=6)
            amt = t["amount"]
            color = "#10B981" if t["type"] == "income" else ("#3B82F6" if t["type"] == "transfer" else "#EF4444")
            sign = "+" if t["type"] == "income" else ("↔" if t["type"] == "transfer" else "-")
            ctk.CTkLabel(f, text=f"{sign}{utils.money2(amt, 'XOF')} FCFA", text_color=color,
                         font=ctk.CTkFont(weight="bold")).grid(row=0, column=3, padx=(6, 0))
