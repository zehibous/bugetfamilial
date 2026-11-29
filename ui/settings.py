import customtkinter as ctk
from tkinter import messagebox, filedialog
import os
import shutil
import json

import database as db
import utils


class SettingsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Paramètres", font=ctk.CTkFont(size=24, weight="bold"))\
            .grid(row=0, column=0, sticky="w", padx=10, pady=(5, 12))

        # Appearance
        sec = ctk.CTkFrame(self, corner_radius=12)
        sec.grid(row=1, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(sec, text="Apparence", font=ctk.CTkFont(size=16, weight="bold"))\
            .pack(anchor="w", padx=14, pady=(10, 4))
        row = ctk.CTkFrame(sec, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=6)
        ctk.CTkLabel(row, text="Thème").pack(side="left")
        self.theme_var = ctk.StringVar(value=ctk.get_appearance_mode())
        ctk.CTkOptionMenu(row, values=["Dark", "Light", "System"], variable=self.theme_var,
                          command=self._theme).pack(side="right")

        # Data
        sec2 = ctk.CTkFrame(self, corner_radius=12)
        sec2.grid(row=2, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(sec2, text="Données", font=ctk.CTkFont(size=16, weight="bold"))\
            .pack(anchor="w", padx=14, pady=(10, 4))

        r1 = ctk.CTkFrame(sec2, fg_color="transparent")
        r1.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(r1, text="Sauvegarder la base de données").pack(side="left")
        ctk.CTkButton(r1, text="Exporter DB", command=self._backup).pack(side="right")

        r2 = ctk.CTkFrame(sec2, fg_color="transparent")
        r2.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(r2, text="Restaurer la base de données").pack(side="left")
        ctk.CTkButton(r2, text="Importer DB", command=self._restore).pack(side="right")

        r3 = ctk.CTkFrame(sec2, fg_color="transparent")
        r3.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(r3, text="Réinitialiser toutes les données (irréversible)").pack(side="left")
        ctk.CTkButton(r3, text="Réinitialiser", fg_color="#EF4444", command=self._reset).pack(side="right")

        # Updates
        secu = ctk.CTkFrame(self, corner_radius=12)
        secu.grid(row=3, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(secu, text="Mises à jour", font=ctk.CTkFont(size=16, weight="bold"))\
            .pack(anchor="w", padx=14, pady=(10, 4))
        import updater
        ctk.CTkLabel(secu, text=f"Version actuelle : {updater.APP_VERSION}", text_color="gray")\
            .pack(anchor="w", padx=14, pady=2)
        ctk.CTkButton(secu, text="Vérifier les mises à jour", command=self._check_updates)\
            .pack(anchor="w", padx=14, pady=(4, 12))

        # Info
        sec3 = ctk.CTkFrame(self, corner_radius=12)
        sec3.grid(row=4, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(sec3, text="À propos", font=ctk.CTkFont(size=16, weight="bold"))\
            .pack(anchor="w", padx=14, pady=(10, 4))
        ctk.CTkLabel(sec3, text="Budget Familial\nApplication de gestion de budget familial.\n"
                                "Données stockées localement (SQLite).", justify="left")\
            .pack(anchor="w", padx=14, pady=(0, 12))

        # DB path
        sec4 = ctk.CTkFrame(self, corner_radius=12)
        sec4.grid(row=5, column=0, sticky="ew", padx=10, pady=6)
        ctk.CTkLabel(sec4, text="Emplacement de la base", font=ctk.CTkFont(size=16, weight="bold"))\
            .pack(anchor="w", padx=14, pady=(10, 4))
        ctk.CTkLabel(sec4, text=db.DB_PATH, text_color="gray", wraplength=700, justify="left")\
            .pack(anchor="w", padx=14, pady=(0, 12))

    def _theme(self, val):
        ctk.set_appearance_mode(val.lower() if val != "System" else "system")

    def _backup(self):
        path = filedialog.asksaveasfilename(defaultextension=".db",
                                           filetypes=[("SQLite DB", "*.db")],
                                           title="Sauvegarder la base")
        if not path:
            return
        try:
            shutil.copyfile(db.DB_PATH, path)
            messagebox.showinfo("Sauvegarde", f"Sauvegardé vers {path}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def _restore(self):
        path = filedialog.askopenfilename(filetypes=[("SQLite DB", "*.db")], title="Restaurer la base")
        if not path:
            return
        if not messagebox.askyesno("Restaurer", "Remplacer la base actuelle ? L'app devra être redémarrée."):
            return
        try:
            shutil.copyfile(path, db.DB_PATH)
            messagebox.showinfo("Restauré", "Base restaurée. Redémarrez l'application.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def _check_updates(self):
        import updater
        self._status = ctk.CTkLabel(self, text="Vérification en cours...", text_color="gray")
        self._status.grid(row=6, column=0, padx=10, pady=4, sticky="w")
        def cb(res):
            self.after(0, lambda: self._on_check_result(res))
        updater.check_for_updates(cb)

    def _on_check_result(self, res):
        try:
            if hasattr(self, "_status"):
                self._status.destroy()
        except Exception:
            pass
        if res:
            from .update_dialog import UpdateDialog
            UpdateDialog(self, res)
        else:
            messagebox.showinfo("Mises à jour", "Vous utilisez la dernière version.")

    def _reset(self):
        if not messagebox.askyesno("Réinitialiser", "Supprimer TOUTES les données ? Irréversible."):
            return
        try:
            if os.path.exists(db.DB_PATH):
                os.remove(db.DB_PATH)
            db.init_db()
            self.app.refresh_current()
            messagebox.showinfo("Réinitialisé", "Données réinitialisées.")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
