import customtkinter as ctk
from tkinter import messagebox
from datetime import date

import database as db
import utils


class GoalDialog(ctk.CTkToplevel):
    def __init__(self, parent, app, goal=None):
        super().__init__(parent)
        self.app = app
        self.goal = goal
        self.title("Modifier l'objectif" if goal else "Nouvel objectif")
        self.geometry("420x400")
        self.resizable(False, False)
        self.grab_set()
        self.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(self, text="Nom").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.name = ctk.CTkEntry(self)
        self.name.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if goal:
            self.name.insert(0, goal["name"])
        r += 1

        ctk.CTkLabel(self, text="Montant cible (FCFA)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.target = ctk.CTkEntry(self)
        self.target.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if goal:
            self.target.insert(0, str(goal["target_amount"]))
        r += 1

        ctk.CTkLabel(self, text="Déjà épargné (FCFA)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.current = ctk.CTkEntry(self)
        self.current.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if goal:
            self.current.insert(0, str(goal["current_amount"]))
        else:
            self.current.insert(0, "0")
        r += 1

        ctk.CTkLabel(self, text="Échéance (AAAA-MM-JJ)").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.deadline = ctk.CTkEntry(self)
        self.deadline.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if goal and goal.get("deadline"):
            self.deadline.insert(0, goal["deadline"])
        r += 1

        ctk.CTkLabel(self, text="Compte lié").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        accounts = db.list_accounts()
        self.acc_map = {"— Aucun —": None}
        for a in accounts:
            self.acc_map[a["name"]] = a["id"]
        cur = "— Aucun —"
        if goal and goal.get("account_id"):
            for k, v in self.acc_map.items():
                if v == goal["account_id"]:
                    cur = k
        self.acc_var = ctk.StringVar(value=cur)
        ctk.CTkOptionMenu(self, values=list(self.acc_map.keys()), variable=self.acc_var).grid(
            row=r, column=1, padx=12, pady=6, sticky="ew")
        r += 1

        ctk.CTkLabel(self, text="Icône").grid(row=r, column=0, padx=12, pady=6, sticky="w")
        self.icon = ctk.CTkEntry(self)
        self.icon.grid(row=r, column=1, padx=12, pady=6, sticky="ew")
        if goal:
            self.icon.insert(0, goal["icon"])
        else:
            self.icon.insert(0, "🎯")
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
            target = float(self.target.get().replace(",", "."))
            current = float(self.current.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erreur", "Montant invalide.")
            return
        deadline = self.deadline.get().strip() or None
        if deadline:
            if not utils.parse_date(deadline):
                messagebox.showerror("Erreur", "Date invalide.")
                return
            deadline = utils.parse_date(deadline)
        icon = self.icon.get().strip() or "🎯"
        acc_id = self.acc_map.get(self.acc_var.get())
        if self.goal:
            db.update_goal(self.goal["id"], name=name, target_amount=target, current_amount=current,
                           deadline=deadline, account_id=acc_id, icon=icon)
        else:
            db.add_goal(name, target, current_amount=current, deadline=deadline, account_id=acc_id, icon=icon)
        self.app.refresh_current()
        self.destroy()


class GoalsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ctk.CTkLabel(hdr, text="Objectifs d'épargne", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="+ Nouvel objectif", command=self._add).pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.scroll.grid(row=1, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure((0, 1), weight=1)

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        goals = db.list_goals()
        if not goals:
            ctk.CTkLabel(self.scroll, text="Aucun objectif.", text_color="gray").pack(pady=20)
            return
        for i, g in enumerate(goals):
            card = ctk.CTkFrame(self.scroll, corner_radius=12)
            card.grid(row=i // 2, column=i % 2, padx=8, pady=8, sticky="nsew")
            card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card, text=f"{g['icon']}  {g['name']}", font=ctk.CTkFont(size=16, weight="bold"))\
                .grid(row=0, column=0, padx=14, pady=(12, 2), sticky="w")
            target = g["target_amount"]
            current = g["current_amount"]
            pct = (current / target) if target else 0
            pct = min(max(pct, 0), 1)
            ctk.CTkLabel(card, text=f"{utils.money(current)} / {utils.money(target)}",
                         font=ctk.CTkFont(size=13)).grid(row=1, column=0, padx=14, pady=2, sticky="w")
            if g.get("deadline"):
                ctk.CTkLabel(card, text=f"Échéance : {g['deadline']}", text_color="gray",
                             font=ctk.CTkFont(size=11)).grid(row=2, column=0, padx=14, pady=0, sticky="w")
            bar = ctk.CTkProgressBar(card, progress_color="#10B981")
            bar.grid(row=3, column=0, padx=14, pady=8, sticky="ew")
            bar.set(pct)
            ctk.CTkLabel(card, text=f"{pct*100:.0f}% atteint", font=ctk.CTkFont(size=11, weight="bold"),
                         text_color="#10B981").grid(row=4, column=0, padx=14, pady=0, sticky="w")

            bf = ctk.CTkFrame(card, fg_color="transparent")
            bf.grid(row=5, column=0, padx=14, pady=(8, 12), sticky="w")
            ctk.CTkButton(bf, text="+ Contribuer", width=100, height=28, fg_color="#10B981",
                          command=lambda goal=g: self._contribute(goal)).pack(side="left", padx=2)
            ctk.CTkButton(bf, text="Modifier", width=80, height=28, fg_color="gray40",
                          command=lambda goal=g: self._edit(goal)).pack(side="left", padx=2)
            ctk.CTkButton(bf, text="Supprimer", width=80, height=28, fg_color="#EF4444",
                          command=lambda goal=g: self._delete(goal)).pack(side="left", padx=2)

    def _add(self):
        GoalDialog(self, self.app)

    def _edit(self, g):
        GoalDialog(self, self.app, goal=g)

    def _contribute(self, g):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Contribution")
        dlg.geometry("320x160")
        dlg.resizable(False, False)
        dlg.grab_set()
        ctk.CTkLabel(dlg, text=f"Ajouter à « {g['name']} »").pack(pady=(12, 4))
        e = ctk.CTkEntry(dlg, placeholder_text="Montant (€)")
        e.pack(padx=20, pady=6, fill="x")
        e.focus()
        def save():
            try:
                v = float(e.get().replace(",", "."))
            except ValueError:
                messagebox.showerror("Erreur", "Montant invalide.", parent=dlg)
                return
            db.update_goal(g["id"], current_amount=round(g["current_amount"] + v))
            dlg.destroy()
            self.app.refresh_current()
            self.refresh()
        bf = ctk.CTkFrame(dlg, fg_color="transparent")
        bf.pack(pady=8)
        ctk.CTkButton(bf, text="Annuler", fg_color="gray40", command=dlg.destroy).pack(side="left", padx=4)
        ctk.CTkButton(bf, text="Ajouter", command=save).pack(side="left", padx=4)

    def _delete(self, g):
        if messagebox.askyesno("Supprimer", f"Supprimer l'objectif « {g['name']} » ?"):
            db.delete_goal(g["id"])
            self.app.refresh_current()
            self.refresh()
