import customtkinter as ctk
from tkinter import messagebox
from datetime import date

import database as db
import utils

TYPE_FR = {"income": "Revenu", "expense": "Dépense", "transfer": "Virement"}
TYPE_REV = {v: k for k, v in TYPE_FR.items()}


class MonthEndWizard(ctk.CTkToplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title("Assistant fin de mois")
        self.geometry("620x720")
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=0)
        self.scroll.grid(row=0, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.scroll, text="Assistant fin de mois", font=ctk.CTkFont(size=20, weight="bold"))\
            .pack(pady=(12, 4))
        ctk.CTkLabel(self.scroll, text="Saisissez vos revenus du mois, puis validez.",
                     text_color="gray").pack(pady=(0, 12))

        accounts = db.list_accounts()
        self.acc_names = [a["name"] for a in accounts]
        self.acc_map = {a["name"]: a["id"] for a in accounts}
        cats = db.list_categories("income")
        self.inc_cat_names = [f"{c['icon']} {c['name']}" for c in cats]
        self.inc_cat_map = {f"{c['icon']} {c['name']}": c["id"] for c in cats}
        exp_cats = db.list_categories("expense")
        # default account
        default_acc = accounts[0]["name"] if accounts else ""
        default_cat = self.inc_cat_names[0] if self.inc_cat_names else ""

        # Salary section
        sec = ctk.CTkFrame(self.scroll, corner_radius=12)
        sec.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(sec, text="1. Salaire principal", font=ctk.CTkFont(size=14, weight="bold"))\
            .pack(anchor="w", padx=12, pady=(8, 4))
        row = ctk.CTkFrame(sec, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row, text="Montant (FCFA)").pack(side="left")
        self.salary_amt = ctk.CTkEntry(row, width=120)
        self.salary_amt.pack(side="left", padx=6)
        ctk.CTkLabel(row, text="Compte").pack(side="left", padx=(12, 4))
        self.salary_acc = ctk.CTkOptionMenu(row, values=self.acc_names, width=140)
        self.salary_acc.set(default_acc)
        self.salary_acc.pack(side="left", padx=6)
        row2 = ctk.CTkFrame(sec, fg_color="transparent")
        row2.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row2, text="Catégorie").pack(side="left")
        self.salary_cat = ctk.CTkOptionMenu(row2, values=self.inc_cat_names, width=160)
        self.salary_cat.set(next((n for n in self.inc_cat_names if "Salaire" in n), default_cat))
        self.salary_cat.pack(side="left", padx=6)
        ctk.CTkLabel(row2, text="Date").pack(side="left", padx=(12, 4))
        self.salary_date = ctk.CTkEntry(row2, width=110)
        self.salary_date.insert(0, utils.today())
        self.salary_date.pack(side="left", padx=6)
        row3 = ctk.CTkFrame(sec, fg_color="transparent")
        row3.pack(fill="x", padx=12, pady=(4, 8))
        ctk.CTkButton(row3, text="💰 Générer les budgets à partir de ce salaire", fg_color="#8B5CF6",
                      command=self._gen_budgets_now).pack(side="left")

        # Allocation section (visible without scrolling)
        alloc = db.get_salary_allocation()
        alloc_frame = ctk.CTkFrame(self.scroll, corner_radius=12)
        alloc_frame.pack(fill="x", padx=12, pady=6)
        status = f"Répartition configurée : {len(alloc)} catégorie(s)" if alloc else "⚠ Aucune répartition configurée"
        ctk.CTkLabel(alloc_frame, text=status, text_color=("#10B981" if alloc else "#F59E0B"),
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=12, pady=(8, 2))
        if not alloc:
            ctk.CTkButton(alloc_frame, text="Configurer la répartition", fg_color="gray40",
                          command=self._configure_alloc).pack(anchor="w", padx=12, pady=(2, 4))
        self.gen_budgets_var = ctk.BooleanVar(value=bool(alloc))
        ctk.CTkCheckBox(alloc_frame, text="Générer les budgets du mois selon la répartition",
                        variable=self.gen_budgets_var).pack(anchor="w", padx=12, pady=(2, 8))

        # Extra revenues section
        sec2 = ctk.CTkFrame(self.scroll, corner_radius=12)
        sec2.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(sec2, text="2. Revenus supplémentaires", font=ctk.CTkFont(size=14, weight="bold"))\
            .pack(anchor="w", padx=12, pady=(8, 4))
        self.extras_frame = ctk.CTkFrame(sec2, fg_color="transparent")
        self.extras_frame.pack(fill="x", padx=12, pady=4)
        self.extras = []
        ctk.CTkButton(sec2, text="+ Ajouter un revenu supplémentaire", fg_color="gray40",
                      command=self._add_extra).pack(anchor="w", padx=12, pady=(4, 8))

        # Savings transfer section
        sec3 = ctk.CTkFrame(self.scroll, corner_radius=12)
        sec3.pack(fill="x", padx=12, pady=6)
        ctk.CTkLabel(sec3, text="3. Épargne (virement vers Épargne)", font=ctk.CTkFont(size=14, weight="bold"))\
            .pack(anchor="w", padx=12, pady=(8, 4))
        row3b = ctk.CTkFrame(sec3, fg_color="transparent")
        row3b.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row3b, text="Montant à épargner (FCFA)").pack(side="left")
        self.save_amt = ctk.CTkEntry(row3b, width=120)
        self.save_amt.pack(side="left", padx=6)
        ctk.CTkLabel(row3b, text="Depuis").pack(side="left", padx=(12, 4))
        self.save_from = ctk.CTkOptionMenu(row3b, values=self.acc_names, width=140)
        self.save_from.set(default_acc)
        self.save_from.pack(side="left", padx=6)

        # Action buttons
        bf = ctk.CTkFrame(self.scroll, fg_color="transparent")
        bf.pack(pady=12)
        ctk.CTkButton(bf, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(bf, text="Enregistrer tout", fg_color="#10B981", command=self._save_all).pack(side="left", padx=8)

    def _configure_alloc(self):
        from .budgets import AllocationDialog
        AllocationDialog(self, self.app)

    def _gen_budgets_now(self):
        s = self.salary_amt.get().strip()
        if not s:
            messagebox.showerror("Erreur", "Saisissez d'abord le montant du salaire.", parent=self)
            return
        try:
            amt = float(s.replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide.", parent=self)
            return
        if amt <= 0:
            messagebox.showerror("Erreur", "Montant invalide.", parent=self)
            return
        alloc = db.get_salary_allocation()
        if not alloc:
            messagebox.showerror("Erreur", "Aucune répartition configurée. Cliquez sur 'Configurer la répartition'.",
                                 parent=self)
            return
        m = (self.salary_date.get().strip() or utils.today())[:7]
        db.apply_salary_allocation(amt, m)
        messagebox.showinfo("Budgets générés",
                            f"Budgets créés pour {m} selon la répartition.", parent=self)

    def _add_extra(self):
        frame = ctk.CTkFrame(self.extras_frame, corner_radius=8)
        frame.pack(fill="x", pady=4)
        frame.grid_columnconfigure(1, weight=1)
        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x", padx=8, pady=4)
        ctk.CTkLabel(row, text="Montant").pack(side="left")
        amt = ctk.CTkEntry(row, width=100)
        amt.pack(side="left", padx=6)
        ctk.CTkLabel(row, text="Libellé").pack(side="left", padx=(8, 4))
        desc = ctk.CTkEntry(row, width=140)
        desc.pack(side="left", padx=6)
        ctk.CTkLabel(row, text="Compte").pack(side="left", padx=(8, 4))
        acc = ctk.CTkOptionMenu(row, values=self.acc_names, width=120)
        acc.set(self.acc_names[0] if self.acc_names else "")
        acc.pack(side="left", padx=6)
        ctk.CTkButton(row, text="✕", width=28, fg_color="#EF4444",
                      command=lambda f=frame: self._remove_extra(f)).pack(side="left", padx=4)
        self.extras.append({"frame": frame, "amt": amt, "desc": desc, "acc": acc})

    def _remove_extra(self, frame):
        for e in self.extras:
            if e["frame"] == frame:
                self.extras.remove(e)
                break
        frame.destroy()

    def _save_all(self):
        created = 0
        # salary
        s = self.salary_amt.get().strip()
        if s:
            try:
                amt = float(s.replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Montant salaire invalide.", parent=self)
                return
            if amt > 0:
                acc_id = self.acc_map.get(self.salary_acc.get())
                cat_id = self.inc_cat_map.get(self.salary_cat.get())
                db.add_transaction(self.salary_date.get().strip() or utils.today(), amt, "income",
                                   acc_id, category_id=cat_id, description="Salaire")
                created += 1
                if self.gen_budgets_var.get():
                    m = (self.salary_date.get().strip() or utils.today())[:7]
                    db.apply_salary_allocation(amt, m)
        # extras
        for e in self.extras:
            s = e["amt"].get().strip()
            if not s:
                continue
            try:
                amt = float(s.replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Montant revenu supplémentaire invalide.", parent=self)
                return
            if amt > 0:
                acc_id = self.acc_map.get(e["acc"].get())
                db.add_transaction(utils.today(), amt, "income", acc_id,
                                   description=e["desc"].get().strip() or "Revenu supplémentaire",
                                   category_id=self.inc_cat_map.get(next((n for n in self.inc_cat_names if "Autres" in n or "autres" in n.lower()), self.inc_cat_names[0] if self.inc_cat_names else None)))
                created += 1
        # savings transfer
        s = self.save_amt.get().strip()
        if s:
            try:
                amt = float(s.replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Montant épargne invalide.", parent=self)
                return
            if amt > 0:
                from_acc = self.acc_map.get(self.save_from.get())
                to_acc = self.acc_map.get("Épargne")
                if to_acc is None:
                    # find savings account
                    for a in db.list_accounts():
                        if "pagne" in a["name"].lower() or "saving" in a["name"].lower():
                            to_acc = a["id"]; break
                if to_acc is None:
                    messagebox.showerror("Erreur", "Compte Épargne introuvable.", parent=self)
                    return
                db.add_transaction(utils.today(), amt, "transfer", from_acc, to_account_id=to_acc,
                                   description="Épargne mensuelle")
                created += 1
        self.app.refresh_current()
        messagebox.showinfo("Terminé", f"{created} opération(s) enregistrée(s).", parent=self)
        self.destroy()