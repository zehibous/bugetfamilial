import customtkinter as ctk
from tkinter import messagebox

import database as db
import utils

TYPE_LABELS = utils.ACCOUNT_TYPES


class AccountDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, account=None):
        super().__init__(parent)
        self.app = app
        self.account = account
        self.title("Modifier le compte" if account else "Nouveau compte")
        self.geometry("420x420")
        self.resizable(False, False)
        self.grab_set()
        self.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(self, text="Nom").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.name = ctk.CTkEntry(self)
        self.name.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if account:
            self.name.insert(0, account["name"])
        r += 1

        ctk.CTkLabel(self, text="Type").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        type_init = account["type"] if account else "checking"
        fr_type = {v: k for k, v in TYPE_LABELS.items()}  # label->key not needed; build reverse
        # map key -> french label
        key_to_fr = TYPE_LABELS  # key -> french
        fr_to_key = {v: k for k, v in TYPE_LABELS.items()}
        self.type_var = ctk.StringVar(value=key_to_fr.get(type_init, type_init))
        self.type_reverse = fr_to_key
        ctk.CTkOptionMenu(self, values=list(TYPE_LABELS.values()),
                          variable=self.type_var).grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Solde initial").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.balance = ctk.CTkEntry(self)
        self.balance.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if account:
            self.balance.insert(0, str(account["balance"]))
        else:
            self.balance.insert(0, "0")
        r += 1

        ctk.CTkLabel(self, text="Devise").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.cur_var = ctk.StringVar(value=account["currency"] if account else "XOF")
        ctk.CTkOptionMenu(self, values=utils.CURRENCIES, variable=self.cur_var).grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Couleur").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.color_var = ctk.StringVar(value=account["color"] if account else utils.COLORS[0])
        cf = ctk.CTkFrame(self, fg_color="transparent")
        cf.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        for c in utils.COLORS:
            b = ctk.CTkButton(cf, text="", width=24, height=24, corner_radius=12,
                              fg_color=c, hover_color=c,
                              command=lambda col=c: self.color_var.set(col))
            b.pack(side="left", padx=2)
        r += 1

        ctk.CTkLabel(self, text="Icône").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.icon = ctk.CTkEntry(self, placeholder_text="🏦")
        self.icon.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if account:
            self.icon.insert(0, account["icon"])
        else:
            self.icon.insert(0, "🏦")
        r += 1

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.grid(row=r, column=0, columnspan=2, pady=16)
        ctk.CTkButton(btns, text="Annuler", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        ctk.CTkButton(btns, text="Enregistrer", command=self._save).pack(side="left", padx=8)

    def _save(self):
        name = self.name.get().strip()
        if not name:
            messagebox.showerror("Erreur", "Nom requis.")
            return
        try:
            bal = float(self.balance.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Solde invalide.")
            return
        icon = self.icon.get().strip() or "🏦"
        color = self.color_var.get()
        ttype = self.type_reverse.get(self.type_var.get(), self.type_var.get())
        if self.account:
            db.update_account(self.account["id"], name=name, type=ttype,
                             balance=bal, currency=self.cur_var.get(), color=color, icon=icon)
        else:
            db.add_account(name, type_=ttype, balance=bal,
                          currency=self.cur_var.get(), color=color, icon=icon)
        self.app.refresh_current()
        self.destroy()


class AccountsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ctk.CTkLabel(hdr, text="Comptes", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="+ Nouveau compte", command=self._add).pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=1, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure((0, 1, 2), weight=1)

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        accounts = db.list_accounts()
        if not accounts:
            ctk.CTkLabel(self.scroll, text="Aucun compte.", text_color="gray").pack(pady=20)
            return
        for i, a in enumerate(accounts):
            card = ctk.CTkFrame(self.scroll, corner_radius=12)
            card.grid(row=i // 3, column=i % 3, padx=8, pady=8, sticky="nsew")
            card.grid_columnconfigure(0, weight=1)
            # color strip
            strip = ctk.CTkFrame(card, height=6, fg_color=a["color"], corner_radius=0)
            strip.grid(row=0, column=0, sticky="ew")
            ctk.CTkLabel(card, text=f"{a['icon']}  {a['name']}", font=ctk.CTkFont(size=16, weight="bold"))\
                .grid(row=1, column=0, padx=14, pady=(10, 2), sticky="w")
            ctk.CTkLabel(card, text=TYPE_LABELS.get(a["type"], a["type"]), text_color="gray", font=ctk.CTkFont(size=11))\
                .grid(row=2, column=0, padx=14, pady=0, sticky="w")
            ctk.CTkLabel(card, text=utils.money(a["balance"], a["currency"]), font=ctk.CTkFont(size=24, weight="bold"),
                         text_color=a["color"]).grid(row=3, column=0, padx=14, pady=(8, 10), sticky="w")
            bf = ctk.CTkFrame(card, fg_color="transparent")
            bf.grid(row=4, column=0, padx=14, pady=(0, 12), sticky="w")
            ctk.CTkButton(bf, text="Modifier", width=80, height=28, fg_color="gray40",
                          command=lambda acc=a: self._edit(acc)).pack(side="left", padx=2)
            ctk.CTkButton(bf, text="Supprimer", width=80, height=28, fg_color="#EF4444",
                          command=lambda acc=a: self._delete(acc)).pack(side="left", padx=2)

    def _add(self):
        AccountDialog(self, self.app)

    def _edit(self, a):
        AccountDialog(self, self.app, account=a)

    def _delete(self, a):
        if messagebox.askyesno("Supprimer", f"Supprimer le compte « {a['name']} » et ses transactions ?"):
            db.delete_account(a["id"])
            self.app.refresh_current()
            self.refresh()
