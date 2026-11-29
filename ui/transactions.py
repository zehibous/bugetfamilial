import customtkinter as ctk
from tkinter import messagebox
from datetime import date, timedelta
import calendar

import database as db
import utils

TYPE_LABELS = {"income": "Revenu", "expense": "Dépense", "transfer": "Virement"}


class TransactionDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, transaction=None):
        super().__init__(parent)
        self.app = app
        self.transaction = transaction
        self.title("Modifier la transaction" if transaction else "Nouvelle transaction")
        self.geometry("520x620")
        self.resizable(False, False)
        self.grab_set()

        self.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(self, text="Type").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        type_init = transaction["type"] if transaction else "expense"
        # map stored -> french label
        fr_map = {"expense": "Dépense", "income": "Revenu", "transfer": "Virement"}
        self.type_var = ctk.StringVar(value=fr_map.get(type_init, "Dépense"))
        self.type_reverse = {v: k for k, v in fr_map.items()}
        ctk.CTkOptionMenu(self, values=list(fr_map.values()),
                          variable=self.type_var).grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Montant (FCFA)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.amount = ctk.CTkEntry(self)
        self.amount.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if transaction:
            self.amount.insert(0, str(transaction["amount"]))
        r += 1

        ctk.CTkLabel(self, text="Date (AAAA-MM-JJ)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.date_e = ctk.CTkEntry(self)
        self.date_e.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        self.date_e.insert(0, transaction["date"] if transaction else utils.today())
        r += 1

        ctk.CTkLabel(self, text="Compte").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        accounts = db.list_accounts()
        self.acc_map = {a["name"]: a["id"] for a in accounts}
        self.acc_var = ctk.StringVar(value=next((a["name"] for a in accounts
                                               if transaction and a["id"] == transaction["account_id"]), accounts[0]["name"] if accounts else ""))
        self.acc_menu = ctk.CTkOptionMenu(self, values=list(self.acc_map.keys()), variable=self.acc_var)
        self.acc_menu.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Catégorie").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        cats = db.list_categories()
        self.cat_map = {"— Aucune —": None}
        for c in cats:
            self.cat_map[f"{c['icon']} {c['name']} ({'Revenu' if c['type']=='income' else 'Dépense'})"] = c["id"]
        # filter by type later via refresh; store all
        self.cat_var = ctk.StringVar()
        # set current
        cur_cat = None
        if transaction and transaction.get("category_id"):
            for k, v in self.cat_map.items():
                if v == transaction["category_id"]:
                    cur_cat = k
        self.cat_var.set(cur_cat or "— Aucune —")
        self.cat_menu = ctk.CTkOptionMenu(self, values=list(self.cat_map.keys()), variable=self.cat_var)
        self.cat_menu.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Compte destination\n(virement)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.to_map = {"— Aucun —": None}
        for a in accounts:
            self.to_map[a["name"]] = a["id"]
        cur_to = "— Aucun —"
        if transaction and transaction.get("to_account_id"):
            for k, v in self.to_map.items():
                if v == transaction["to_account_id"]:
                    cur_to = k
        self.to_var = ctk.StringVar(value=cur_to)
        self.to_menu = ctk.CTkOptionMenu(self, values=list(self.to_map.keys()), variable=self.to_var)
        self.to_menu.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Description").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.desc = ctk.CTkEntry(self, placeholder_text="Libellé")
        self.desc.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if transaction and transaction.get("description"):
            self.desc.insert(0, transaction["description"])
        r += 1

        ctk.CTkLabel(self, text="Bénéficiaire").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.payee = ctk.CTkEntry(self)
        self.payee.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if transaction and transaction.get("payee"):
            self.payee.insert(0, transaction["payee"])
        r += 1

        ctk.CTkLabel(self, text="Tags").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.tags = ctk.CTkEntry(self, placeholder_text="séparés par virgule")
        self.tags.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if transaction and transaction.get("tags"):
            self.tags.insert(0, transaction["tags"])
        r += 1

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=r, column=0, columnspan=2, pady=16)
        ctk.CTkButton(btns, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(btns, text="Enregistrer", command=self._save).pack(side="left", padx=8)

        # Update category menu when type changes
        self.type_var.trace_add("write", lambda *a: self._filter_cats())
        self._filter_cats()

    def _filter_cats(self):
        t = self.type_reverse.get(self.type_var.get(), "expense")
        if t == "transfer":
            vals = ["— Aucune —"]
        elif t == "income":
            vals = ["— Aucune —"] + [k for k, v in self.cat_map.items()
                                     if v is None or any(c["id"] == v and c["type"] == "income"
                                                         for c in db.list_categories("income"))]
        else:
            vals = ["— Aucune —"] + [k for k, v in self.cat_map.items()
                                     if v is None or any(c["id"] == v and c["type"] == "expense"
                                                         for c in db.list_categories("expense"))]
        # preserve current selection
        cur = self.cat_var.get()
        self.cat_menu.configure(values=vals)
        if cur not in vals:
            self.cat_var.set("— Aucune —")

    def _save(self):
        try:
            amt = float(self.amount.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide.")
            return
        if amt <= 0:
            messagebox.showerror("Erreur", "Le montant doit être positif.")
            return
        d = self.date_e.get().strip()
        if not utils.parse_date(d):
            messagebox.showerror("Erreur", "Date invalide (AAAA-MM-JJ).")
            return
        d = utils.parse_date(d)
        acc_id = self.acc_map.get(self.acc_var.get())
        if not acc_id:
            messagebox.showerror("Erreur", "Compte requis.")
            return
        cat_id = self.cat_map.get(self.cat_var.get())
        to_id = self.to_map.get(self.to_var.get())
        ttype = self.type_reverse.get(self.type_var.get(), "expense")
        if ttype == "transfer" and not to_id:
            messagebox.showerror("Erreur", "Compte destination requis pour un virement.")
            return

        if self.transaction:
            db.update_transaction(self.transaction["id"],
                                  date=d, amount=amt, type=ttype, account_id=acc_id,
                                  category_id=cat_id, to_account_id=to_id,
                                  description=self.desc.get().strip() or None,
                                  payee=self.payee.get().strip() or None,
                                  tags=self.tags.get().strip() or None)
        else:
            db.add_transaction(d, amt, ttype, acc_id, category_id=cat_id,
                               to_account_id=to_id, description=self.desc.get().strip() or None,
                               payee=self.payee.get().strip() or None, tags=self.tags.get().strip() or None)
        self.app.refresh_current()
        self.destroy()


class TransactionsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        hdr.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(hdr, text="Transactions", font=ctk.CTkFont(size=24, weight="bold"))\
            .grid(row=0, column=0, sticky="w")
        ctk.CTkButton(hdr, text="🔄 Récurrences", fg_color="gray40",
                      command=self._recurring).grid(row=0, column=1, padx=6)
        ctk.CTkButton(hdr, text="+ Ajouter", command=self._add).grid(row=0, column=2, padx=6)

        # Filters
        filt = ctk.CTkFrame(self, corner_radius=12)
        filt.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        for i in range(8):
            filt.grid_columnconfigure(i, weight=1 if i in (3,) else 0)

        ctk.CTkLabel(filt, text="Recherche").grid(row=0, column=0, padx=6, pady=6)
        self.search = ctk.CTkEntry(filt, placeholder_text="libellé, bénéficiaire...")
        self.search.grid(row=0, column=1, padx=6, pady=6, sticky="ew")
        self.search.bind("<Return>", lambda e: self.refresh())

        ctk.CTkLabel(filt, text="Type").grid(row=0, column=2, padx=6, pady=6)
        self.type_var = ctk.StringVar(value="Tous")
        self.type_labels = {"Tous": None, "Revenu": "income", "Dépense": "expense", "Virement": "transfer"}
        ctk.CTkOptionMenu(filt, values=list(self.type_labels.keys()),
                          variable=self.type_var).grid(row=0, column=3, padx=6, pady=6, sticky="ew")

        ctk.CTkLabel(filt, text="Compte").grid(row=1, column=0, padx=6, pady=6)
        accounts = db.list_accounts()
        self.acc_options = ["Tous"] + [a["name"] for a in accounts]
        self.acc_map = {a["name"]: a["id"] for a in accounts}
        self.acc_var = ctk.StringVar(value="Tous")
        ctk.CTkOptionMenu(filt, values=self.acc_options, variable=self.acc_var).grid(row=1, column=1, padx=6, pady=6, sticky="ew")

        ctk.CTkLabel(filt, text="Catégorie").grid(row=1, column=2, padx=6, pady=6)
        cats = db.list_categories()
        self.cat_options = ["Toutes"] + [f"{c['icon']} {c['name']}" for c in cats]
        self.cat_map = {f"{c['icon']} {c['name']}": c["id"] for c in cats}
        self.cat_var = ctk.StringVar(value="Toutes")
        ctk.CTkOptionMenu(filt, values=self.cat_options, variable=self.cat_var).grid(row=1, column=3, padx=6, pady=6, sticky="ew")

        ctk.CTkLabel(filt, text="Du").grid(row=2, column=0, padx=6, pady=6)
        self.start_e = ctk.CTkEntry(filt, placeholder_text="AAAA-MM-JJ")
        self.start_e.grid(row=2, column=1, padx=6, pady=6, sticky="ew")
        ctk.CTkLabel(filt, text="Au").grid(row=2, column=2, padx=6, pady=6)
        self.end_e = ctk.CTkEntry(filt, placeholder_text="AAAA-MM-JJ")
        self.end_e.grid(row=2, column=3, padx=6, pady=6, sticky="ew")

        ctk.CTkButton(filt, text="Filtrer", command=self.refresh).grid(row=2, column=4, padx=6, pady=6)
        ctk.CTkButton(filt, text="Réinitialiser", fg_color="gray40",
                      command=self._reset).grid(row=2, column=5, padx=6, pady=6)

        # List
        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=2, column=0, sticky="nsew", pady=(0, 0))
        self.scroll.grid_columnconfigure(0, weight=1)

        # Footer total
        self.total_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(weight="bold"))
        self.total_lbl.grid(row=3, column=0, sticky="e", pady=6)

    def _reset(self):
        self.search.delete(0, "end")
        self.type_var.set("Tous")
        self.acc_var.set("Tous")
        self.cat_var.set("Toutes")
        self.start_e.delete(0, "end")
        self.end_e.delete(0, "end")
        self.refresh()

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        t = self.type_var.get()
        type_ = self.type_labels.get(t)
        acc = self.acc_var.get()
        acc_id = self.acc_map.get(acc) if acc != "Tous" else None
        cat = self.cat_var.get()
        cat_id = self.cat_map.get(cat) if cat != "Toutes" else None
        start = self.start_e.get().strip() or None
        end = self.end_e.get().strip() or None
        if start:
            start = utils.parse_date(start)
        if end:
            end = utils.parse_date(end)
        search = self.search.get().strip() or None

        rows = db.list_transactions(account_id=acc_id, category_id=cat_id, type_=type_,
                                    start=start, end=end, search=search, limit=500)

        if not rows:
            ctk.CTkLabel(self.scroll, text="Aucune transaction.", text_color="gray").pack(pady=20)
            self.total_lbl.configure(text="")
            return

        # header
        h = ctk.CTkFrame(self.scroll, fg_color="transparent")
        h.pack(fill="x", pady=(4, 2))
        for i, (txt, w) in enumerate([("", 30), ("Date", 90), ("Description", 0), ("Compte", 120), ("Montant", 100), ("", 80)]):
            lbl = ctk.CTkLabel(h, text=txt, text_color="gray", font=ctk.CTkFont(size=11, weight="bold"))
            if w:
                lbl.configure(width=w)
            lbl.pack(side="left" if i < 5 else "right", padx=4)
        # expand desc
        # Actually use grid for better control
        # Redo with grid:
        for w in self.scroll.winfo_children():
            w.destroy()

        header = ctk.CTkFrame(self.scroll, fg_color=("gray85", "gray25"))
        header.pack(fill="x", pady=(2, 4))
        header.grid_columnconfigure(2, weight=1)
        for col, (txt, width) in enumerate([("", 34), ("Date", 92), ("Description", None), ("Compte", 130), ("Montant", 100), ("Actions", 90)]):
            l = ctk.CTkLabel(header, text=txt, font=ctk.CTkFont(size=11, weight="bold"), text_color="gray")
            if width:
                l.configure(width=width)
            l.grid(row=0, column=col, padx=4, pady=4, sticky="w" if col == 2 else "")

        total = 0.0
        for idx, t in enumerate(rows):
            rowf = ctk.CTkFrame(self.scroll, fg_color="transparent")
            rowf.pack(fill="x", pady=1)
            rowf.grid_columnconfigure(2, weight=1)

            icon = t.get("category_icon") or ("💰" if t["type"] == "income" else ("↔" if t["type"] == "transfer" else "💸"))
            ctk.CTkLabel(rowf, text=icon, width=34).grid(row=0, column=0, padx=4)
            ctk.CTkLabel(rowf, text=t["date"], width=92).grid(row=0, column=1, padx=4)
            desc = t.get("description") or t.get("payee") or t.get("category_name") or "—"
            ctk.CTkLabel(rowf, text=desc, anchor="w").grid(row=0, column=2, padx=4, sticky="w")
            ctk.CTkLabel(rowf, text=t.get("account_name") or "—", width=130).grid(row=0, column=3, padx=4)
            amt = t["amount"]
            color = "#10B981" if t["type"] == "income" else ("#3B82F6" if t["type"] == "transfer" else "#EF4444")
            sign = "+" if t["type"] == "income" else ("↔" if t["type"] == "transfer" else "-")
            ctk.CTkLabel(rowf, text=f"{sign}{utils.money2(amt, 'XOF')} FCFA", text_color=color,
                         font=ctk.CTkFont(weight="bold"), width=100).grid(row=0, column=4, padx=4)
            ab = ctk.CTkFrame(rowf, fg_color="transparent")
            ab.grid(row=0, column=5, padx=4)
            ctk.CTkButton(ab, text="✏", width=28, height=24, fg_color="gray40",
                          command=lambda tr=t: self._edit(tr)).pack(side="left", padx=1)
            ctk.CTkButton(ab, text="🗑", width=28, height=24, fg_color="#EF4444",
                          command=lambda tr=t: self._delete(tr)).pack(side="left", padx=1)

            if t["type"] == "income":
                total += amt
            elif t["type"] == "expense":
                total -= amt

        self.total_lbl.configure(text=f"Net affiché : {utils.money(total)}  ({len(rows)} transactions)")

    def _add(self):
        TransactionDialog(self, self.app)

    def _recurring(self):
        from .recurring import RecurringManager
        RecurringManager(self, self.app)

    def _edit(self, t):
        target = db.get_transaction(t["id"])
        if target is None:
            target = t
        TransactionDialog(self, self.app, transaction=target)

    def _delete(self, t):
        if messagebox.askyesno("Supprimer", "Supprimer cette transaction ?"):
            db.delete_transaction(t["id"])
            self.app.refresh_current()
            self.refresh()
