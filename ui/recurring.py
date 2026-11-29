import customtkinter as ctk
from tkinter import messagebox
import calendar

import database as db
import utils

TYPE_FR = {"income": "Revenu", "expense": "Dépense", "transfer": "Virement"}
TYPE_REV = {v: k for k, v in TYPE_FR.items()}


class RecurringDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, rec=None):
        super().__init__(parent)
        self.app = app
        self.rec = rec
        self.title("Modifier la récurrence" if rec else "Nouvelle récurrence")
        self.geometry("520x520")
        self.resizable(False, False)
        self.grab_set()
        self.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(self, text="Type").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        init_type = rec["type"] if rec else "income"
        self.type_var = ctk.StringVar(value=TYPE_FR.get(init_type, "Revenu"))
        ctk.CTkOptionMenu(self, values=list(TYPE_FR.values()), variable=self.type_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Montant (FCFA)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.amount = ctk.CTkEntry(self)
        self.amount.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if rec:
            self.amount.insert(0, str(rec["amount"]))
        r += 1

        ctk.CTkLabel(self, text="Compte").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        accounts = db.list_accounts()
        self.acc_map = {a["name"]: a["id"] for a in accounts}
        init_acc = rec["account_id"] if rec else (accounts[0]["id"] if accounts else None)
        init_name = next((a["name"] for a in accounts if a["id"] == init_acc), accounts[0]["name"] if accounts else "")
        self.acc_var = ctk.StringVar(value=init_name)
        ctk.CTkOptionMenu(self, values=list(self.acc_map.keys()), variable=self.acc_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Catégorie").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        cats = db.list_categories()
        self.cat_map = {"— Aucune —": None}
        for c in cats:
            self.cat_map[f"{c['icon']} {c['name']}"] = c["id"]
        init_cat = None
        if rec and rec.get("category_id"):
            for k, v in self.cat_map.items():
                if v == rec["category_id"]:
                    init_cat = k
        self.cat_var = ctk.StringVar(value=init_cat or "— Aucune —")
        ctk.CTkOptionMenu(self, values=list(self.cat_map.keys()), variable=self.cat_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Compte destination\n(virement)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.to_map = {"— Aucun —": None}
        for a in accounts:
            self.to_map[a["name"]] = a["id"]
        init_to = "— Aucun —"
        if rec and rec.get("to_account_id"):
            for k, v in self.to_map.items():
                if v == rec["to_account_id"]:
                    init_to = k
        self.to_var = ctk.StringVar(value=init_to)
        ctk.CTkOptionMenu(self, values=list(self.to_map.keys()), variable=self.to_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Description").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.desc = ctk.CTkEntry(self)
        self.desc.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if rec and rec.get("description"):
            self.desc.insert(0, rec["description"])
        r += 1

        ctk.CTkLabel(self, text="Jour du mois").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.day = ctk.CTkEntry(self)
        self.day.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        self.day.insert(0, str(rec["day_of_month"]) if rec else "28")
        r += 1

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=r, column=0, columnspan=2, pady=16)
        ctk.CTkButton(btns, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(btns, text="Enregistrer", command=self._save).pack(side="left", padx=8)

    def _save(self):
        try:
            amt = float(self.amount.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide.")
            return
        if amt <= 0:
            messagebox.showerror("Erreur", "Le montant doit être positif.")
            return
        try:
            day = int(self.day.get())
        except ValueError:
            messagebox.showerror("Erreur", "Jour invalide.")
            return
        day = max(1, min(day, 28))
        acc_id = self.acc_map.get(self.acc_var.get())
        if not acc_id:
            messagebox.showerror("Erreur", "Compte requis.")
            return
        cat_id = self.cat_map.get(self.cat_var.get())
        to_id = self.to_map.get(self.to_var.get())
        ttype = TYPE_REV.get(self.type_var.get(), "income")
        if ttype == "transfer" and not to_id:
            messagebox.showerror("Erreur", "Compte destination requis pour un virement.")
            return
        if self.rec:
            db.update_recurring(self.rec["id"], type=ttype, amount=amt, account_id=acc_id,
                                category_id=cat_id, to_account_id=to_id,
                                description=self.desc.get().strip() or None,
                                day_of_month=day)
        else:
            db.add_recurring(ttype, amt, acc_id, category_id=cat_id, to_account_id=to_id,
                             description=self.desc.get().strip() or None, day_of_month=day)
        self.app.refresh_current()
        self.destroy()


class RecurringManager(ctk.CTkToplevel):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.title("Récurrences")
        self.geometry("700x500")
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=12, pady=8)
        ctk.CTkLabel(hdr, text="Transactions récurrentes", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="+ Nouvelle", command=self._add).pack(side="right", padx=4)
        ctk.CTkButton(hdr, text="Générer maintenant", fg_color="#10B981",
                      command=self._process).pack(side="right", padx=4)

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)
        self.scroll.grid_columnconfigure(0, weight=1)
        self.refresh()

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        recs = db.list_recurring()
        if not recs:
            ctk.CTkLabel(self.scroll, text="Aucune récurrence.", text_color="gray").pack(pady=20)
            return
        for r in recs:
            card = ctk.CTkFrame(self.scroll, corner_radius=10)
            card.pack(fill="x", pady=4)
            card.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(card, text=f"{TYPE_FR.get(r['type'],'?')} — {r.get('category_name') or '—'}",
                         font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, padx=12, pady=(8, 2), sticky="w")
            ctk.CTkLabel(card, text=f"{utils.money(r['amount'])}  •  Jour {r['day_of_month']}  •  Prochaine : {r['next_run']}",
                         text_color="gray", font=ctk.CTkFont(size=11)).grid(row=1, column=0, padx=12, pady=2, sticky="w")
            ctk.CTkLabel(card, text=f"Compte : {r.get('account_name') or '—'}", text_color="gray",
                         font=ctk.CTkFont(size=11)).grid(row=2, column=0, padx=12, pady=2, sticky="w")
            bf = ctk.CTkFrame(card, fg_color="transparent")
            bf.grid(row=0, column=1, rowspan=3, padx=12, pady=8, sticky="e")
            ctk.CTkButton(bf, text="Modifier", width=80, height=26, fg_color="gray40",
                          command=lambda rec=r: self._edit(rec)).pack(side="top", pady=2)
            ctk.CTkButton(bf, text="Supprimer", width=80, height=26, fg_color="#EF4444",
                          command=lambda rec=r: self._delete(rec)).pack(side="top", pady=2)

    def _add(self):
        RecurringDialog(self, self.app)
        self.after(200, self.refresh)

    def _edit(self, r):
        full = db.list_recurring()
        target = next((x for x in full if x["id"] == r["id"]), r)
        RecurringDialog(self, self.app, rec=target)
        self.after(200, self.refresh)

    def _delete(self, r):
        if messagebox.askyesno("Supprimer", "Supprimer cette récurrence ?"):
            db.delete_recurring(r["id"])
            self.refresh()

    def _process(self):
        created = db.process_recurring()
        messagebox.showinfo("Généré", f"{len(created)} transaction(s) générée(s).")
        self.app.refresh_current()
        self.refresh()