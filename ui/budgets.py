import customtkinter as ctk
from tkinter import messagebox
import calendar
from datetime import date

import database as db
import utils


class BudgetDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, category, month, current=None):
        super().__init__(parent)
        self.app = app
        self.category = category
        self.month = month
        self.title(f"Budget — {category['icon']} {category['name']}")
        self.geometry("360x200")
        self.resizable(False, False)
        self.grab_set()
        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self, text=f"Mois : {utils.month_label(month)}").grid(row=0, column=0, columnspan=2, padx=12, pady=(12, 6))
        ctk.CTkLabel(self, text="Montant budget (FCFA)").grid(row=1, column=0, padx=12, pady=6, sticky="w")
        self.amt = ctk.CTkEntry(self)
        self.amt.grid(row=1, column=1, padx=12, pady=6, sticky="ew")
        if current is not None:
            self.amt.insert(0, str(current))
        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=2, column=0, columnspan=2, pady=16)
        ctk.CTkButton(btns, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(btns, text="Enregistrer", command=self._save).pack(side="left", padx=8)

    def _save(self):
        try:
            v = float(self.amt.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide.")
            return
        db.set_budget(self.category["id"], self.month, v)
        self.app.refresh_current()
        self.destroy()


class BudgetsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.month = utils.month_now()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ctk.CTkLabel(hdr, text="Budgets mensuels", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        # month nav
        nav = ctk.CTkFrame(hdr, fg_color="transparent")
        nav.pack(side="right")
        ctk.CTkButton(nav, text="⚙ Répartition", fg_color="gray40",
                      command=self._allocation).pack(side="left", padx=2)
        ctk.CTkButton(nav, text="Appliquer la répartition", fg_color="#8B5CF6",
                      command=self._apply_allocation).pack(side="left", padx=2)
        ctk.CTkButton(nav, text="◀", width=36, command=self._prev).pack(side="left", padx=2)
        self.month_lbl = ctk.CTkLabel(nav, text="", width=140, font=ctk.CTkFont(weight="bold"))
        self.month_lbl.pack(side="left", padx=6)
        ctk.CTkButton(nav, text="▶", width=36, command=self._next).pack(side="left", padx=2)

        # Summary card
        self.summary = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13))
        self.summary.grid(row=1, column=0, sticky="w", padx=10, pady=(0, 6))

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=2, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

    def _prev(self):
        y, m = self.month.split("-")
        y, m = int(y), int(m)
        m -= 1
        if m == 0:
            m = 12; y -= 1
        self.month = f"{y:04d}-{m:02d}"
        self.refresh()

    def _next(self):
        y, m = self.month.split("-")
        y, m = int(y), int(m)
        m += 1
        if m == 13:
            m = 1; y += 1
        self.month = f"{y:04d}-{m:02d}"
        self.refresh()

    def refresh(self):
        self.month_lbl.configure(text=utils.month_label(self.month))
        for w in self.scroll.winfo_children():
            w.destroy()

        y, m = self.month.split("-")
        last = calendar.monthrange(int(y), int(m))[1]
        start = f"{self.month}-01"
        end = f"{self.month}-{last:02d}"

        # spending by category this month
        spending = {s["id"]: (s["total"] or 0) for s in db.spending_by_category(start, end)}
        budgets = {b["category_id"]: b for b in db.list_budgets(self.month)}
        cats = db.list_categories("expense")

        total_budget = 0.0
        total_spent = 0.0
        over_count = 0

        for idx, c in enumerate(cats):
            card = ctk.CTkFrame(self.scroll, corner_radius=10)
            card.grid(row=idx, column=0, sticky="ew", padx=6, pady=4)
            card.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(card, text=f"{c['icon']}  {c['name']}", font=ctk.CTkFont(size=13, weight="bold"))\
                .grid(row=0, column=0, columnspan=2, padx=12, pady=(8, 2), sticky="w")

            b = budgets.get(c["id"])
            budget_amt = b["amount"] if b else 0.0
            spent = spending.get(c["id"], 0.0)
            total_budget += budget_amt
            total_spent += spent

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.grid(row=1, column=0, columnspan=2, padx=12, pady=2, sticky="ew")
            info.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(info, text=f"Dépensé : {utils.money(spent)} / {utils.money(budget_amt)}",
                         font=ctk.CTkFont(size=11)).grid(row=0, column=0, sticky="w")
            if budget_amt > 0:
                pct = min(spent / budget_amt, 1.0)
                rest = budget_amt - spent
                color = "#10B981" if pct < 0.7 else ("#F59E0B" if pct < 1 else "#EF4444")
                if rest < 0:
                    over_count += 1
                ctk.CTkLabel(info, text=f"Reste : {utils.money(rest)}", text_color=color,
                             font=ctk.CTkFont(size=11, weight="bold")).grid(row=0, column=1, sticky="e")
                bar = ctk.CTkProgressBar(card, progress_color=color)
                bar.grid(row=2, column=0, columnspan=2, padx=12, pady=(2, 8), sticky="ew")
                bar.set(pct)
            else:
                ctk.CTkLabel(info, text="Aucun budget défini", text_color="gray", font=ctk.CTkFont(size=11))\
                    .grid(row=0, column=1, sticky="e")
                # empty bar
                bar = ctk.CTkProgressBar(card, progress_color="gray")
                bar.grid(row=2, column=0, columnspan=2, padx=12, pady=(2, 8), sticky="ew")
                bar.set(0)

            ctk.CTkButton(card, text="Définir budget", width=120, height=26, fg_color="gray40",
                          command=lambda cat=c, cur=budget_amt if b else None: BudgetDialog(self, self.app, cat, self.month, cur))\
                .grid(row=3, column=0, columnspan=2, padx=12, pady=(0, 8))

        if cats:
            self.summary.configure(
                text=f"Total : {utils.money(total_spent)} dépensés sur {utils.money(total_budget)} budgétés"
                     + (f"   ⚠ {over_count} dépassement(s)" if over_count else ""))
        else:
            ctk.CTkLabel(self.scroll, text="Aucune catégorie de dépense.", text_color="gray").pack(pady=20)
            self.summary.configure(text="")

    def _allocation(self):
        AllocationDialog(self, self.app, on_save=self.refresh)

    def _apply_allocation(self):
        alloc = db.get_salary_allocation()
        if not alloc:
            if messagebox.askyesno("Répartition non configurée",
                                   "Aucune répartition n'est configurée.\nVoulez-vous la configurer maintenant ?"):
                AllocationDialog(self, self.app, on_save=self.refresh)
            return
        dlg = ctk.CTkToplevel(self)
        dlg.title("Appliquer la répartition")
        dlg.geometry("380x200")
        dlg.resizable(False, False)
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="Montant du salaire à répartir (FCFA)").pack(pady=(16, 4))
        ctk.CTkLabel(dlg, text=f"Répartition configurée : {len(alloc)} catégorie(s)",
                     text_color="gray", font=ctk.CTkFont(size=11)).pack()
        e = ctk.CTkEntry(dlg)
        e.pack(padx=20, pady=6, fill="x")
        e.focus()
        def save():
            try:
                amt = float(e.get().replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide.", parent=dlg)
                return
            if amt <= 0:
                messagebox.showerror("Erreur", "Montant invalide.", parent=dlg)
                return
            db.apply_salary_allocation(amt, self.month)
            dlg.destroy()
            self.app.refresh_current()
            self.refresh()
            messagebox.showinfo("Répartition", "Budgets générés selon la répartition.")
        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(pady=8)
        ctk.CTkButton(bf, text="Annuler", fg_color="gray40", command=dlg.destroy).pack(side="left", padx=4)
        ctk.CTkButton(bf, text="Appliquer", command=save).pack(side="left", padx=4)


class AllocationDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, on_save=None):
        super().__init__(parent)
        self.app = app
        self.on_save = on_save
        self.title("Répartition du salaire")
        self.geometry("520x620")
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self, text="Répartition du salaire par catégorie (%)",
                     font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=6)
        self.scroll.grid_columnconfigure(1, weight=1)

        cats = db.list_categories("expense")
        alloc = db.get_salary_allocation()
        self.entries = {}
        for c in cats:
            row = ctk.CTkFrame(self.scroll, fg_color="transparent")
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=f"{c['icon']} {c['name']}", width=200, anchor="w").pack(side="left", padx=4)
            e = ctk.CTkEntry(row, width=80)
            e.pack(side="right", padx=4)
            pct = alloc.get(str(c["id"]), 0)
            e.insert(0, str(pct))
            self.entries[c["id"]] = e

        self.total_lbl = ctk.CTkLabel(self, text="", text_color="gray")
        self.total_lbl.grid(row=2, column=0, padx=12, pady=4)
        self._update_total()
        for e in self.entries.values():
            e.bind("<KeyRelease>", lambda ev: self._update_total())

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.grid(row=3, column=0, pady=12)
        ctk.CTkButton(bf, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(bf, text="Enregistrer", command=self._save).pack(side="left", padx=8)

    def _update_total(self):
        total = 0.0
        for e in self.entries.values():
            try:
                total += float(e.get().replace(",", "."))
            except ValueError:
                pass
        color = "#10B981" if total <= 100 else "#EF4444"
        self.total_lbl.configure(text=f"Total : {total:.0f} %", text_color=color)

    def _save(self):
        alloc = {}
        total = 0.0
        for cid, e in self.entries.items():
            try:
                v = float(e.get().replace(",", "."))
            except ValueError:
                v = 0.0
            if v < 0:
                v = 0.0
            if v > 0:
                alloc[str(cid)] = v
            total += v
        if total > 100:
            messagebox.showerror("Erreur", "La somme des pourcentages dépasse 100%.")
            return
        db.set_salary_allocation(alloc)
        if self.on_save:
            self.on_save()
        self.destroy()
