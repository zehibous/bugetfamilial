import customtkinter as ctk
from tkinter import messagebox

import database as db
import utils


class CategoryDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, category=None):
        super().__init__(parent)
        self.app = app
        self.category = category
        self.title("Modifier la catégorie" if category else "Nouvelle catégorie")
        self.geometry("400x320")
        self.resizable(False, False)
        self.grab_set()
        self.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(self, text="Nom").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.name = ctk.CTkEntry(self)
        self.name.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if category:
            self.name.insert(0, category["name"])
        r += 1

        ctk.CTkLabel(self, text="Type").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        type_init = category["type"] if category else "expense"
        fr_init = "Dépense" if type_init == "expense" else "Revenu"
        self.type_var = ctk.StringVar(value=fr_init)
        self.type_reverse = {"Dépense": "expense", "Revenu": "income"}
        ctk.CTkSegmentedButton(self, values=["Dépense", "Revenu"], variable=self.type_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Couleur").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.color_var = ctk.StringVar(value=category["color"] if category else utils.COLORS[0])
        cf = ctk.CTkFrame(self, fg_color="transparent")
        cf.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        for c in utils.COLORS:
            b = ctk.CTkButton(cf, text="", width=22, height=22, corner_radius=11,
                              fg_color=c, hover_color=c, command=lambda col=c: self.color_var.set(col))
            b.pack(side="left", padx=2)
        r += 1

        ctk.CTkLabel(self, text="Icône").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.icon = ctk.CTkEntry(self, placeholder_text="📁")
        self.icon.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if category:
            self.icon.insert(0, category["icon"])
        else:
            self.icon.insert(0, "📁")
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
        icon = self.icon.get().strip() or "📁"
        ttype = self.type_reverse.get(self.type_var.get(), "expense")
        if self.category:
            db.update_category(self.category["id"], name=name, type=ttype,
                               color=self.color_var.get(), icon=icon)
        else:
            db.add_category(name, ttype, color=self.color_var.get(), icon=icon)
        self.app.refresh_current()
        self.destroy()


class CategoriesPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ctk.CTkLabel(hdr, text="Catégories", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="+ Nouvelle", command=self._add).pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=1, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure((0, 1), weight=1)

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        cats = db.list_categories()
        inc = [c for c in cats if c["type"] == "income"]
        exp = [c for c in cats if c["type"] == "expense"]

        # Income section
        ctk.CTkLabel(self.scroll, text="Revenus", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#10B981").grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(8, 4))
        for i, c in enumerate(inc):
            self._card(c, 1 + i // 2, i % 2)
        next_row = 1 + (len(inc) + 1) // 2 + 1

        ctk.CTkLabel(self.scroll, text="Dépenses", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#EF4444").grid(row=next_row, column=0, columnspan=2, sticky="w", padx=8, pady=(12, 4))
        for i, c in enumerate(exp):
            self._card(c, next_row + 1 + i // 2, i % 2)

    def _card(self, c, row, col):
        card = ctk.CTkFrame(self.scroll, corner_radius=10)
        card.grid(row=row, column=col, padx=6, pady=4, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        strip = ctk.CTkFrame(card, width=6, fg_color=c["color"], corner_radius=0)
        strip.grid(row=0, column=0, rowspan=2, sticky="ns")
        ctk.CTkLabel(card, text=f"{c['icon']}  {c['name']}", font=ctk.CTkFont(size=13, weight="bold"))\
            .grid(row=0, column=1, padx=10, pady=(8, 2), sticky="w")
        bf = ctk.CTkFrame(card, fg_color="transparent")
        bf.grid(row=1, column=1, padx=10, pady=(0, 8), sticky="w")
        ctk.CTkButton(bf, text="Modifier", width=70, height=24, fg_color="gray40",
                      command=lambda cat=c: self._edit(cat)).pack(side="left", padx=2)
        ctk.CTkButton(bf, text="Supprimer", width=70, height=24, fg_color="#EF4444",
                      command=lambda cat=c: self._delete(cat)).pack(side="left", padx=2)

    def _add(self):
        CategoryDialog(self, self.app)

    def _edit(self, c):
        CategoryDialog(self, self.app, category=c)

    def _delete(self, c):
        if messagebox.askyesno("Supprimer", f"Supprimer la catégorie « {c['name']} » ?"):
            db.delete_category(c["id"])
            self.app.refresh_current()
            self.refresh()
