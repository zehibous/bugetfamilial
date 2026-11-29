import customtkinter as ctk
from tkinter import messagebox
import updater
import threading


class UpdateDialog(ctk.CTkToplevel):
    def __init__(self, parent, info):
        super().__init__(parent)
        self.info = info
        self.title("Mise à jour disponible")
        self.geometry("460x320")
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Une nouvelle version est disponible !",
                     font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, padx=12, pady=(16, 4))
        ctk.CTkLabel(self, text=f"Version actuelle : {updater.APP_VERSION}",
                     text_color="gray").grid(row=1, column=0, padx=12, pady=2)
        ctk.CTkLabel(self, text=f"Nouvelle version : {info.get('version', '?')}",
                     text_color="#10B981", font=ctk.CTkFont(weight="bold"))\
            .grid(row=2, column=0, padx=12, pady=2)

        notes = info.get("notes", "")
        if notes:
            ctk.CTkLabel(self, text=notes, wraplength=420, justify="left")\
                .grid(row=3, column=0, padx=12, pady=8)

        self.status = ctk.CTkLabel(self, text="", text_color="gray")
        self.status.grid(row=4, column=0, padx=12, pady=4)

        bf = ctk.CTkFrame(self, fg_color="transparent")
        bf.grid(row=5, column=0, pady=12)
        ctk.CTkButton(bf, text="Plus tard", fg_color="gray40", command=self.destroy).pack(side="left", padx=8)
        self.dl_btn = ctk.CTkButton(bf, text="Télécharger et installer", fg_color="#10B981",
                                    command=self._download)
        self.dl_btn.pack(side="left", padx=8)

    def _download(self):
        self.dl_btn.configure(state="disabled", text="Téléchargement...")
        self.status.configure(text="Téléchargement en cours...")

        def progress(downloaded, total):
            pct = int(downloaded / total * 100) if total else 0
            self.after(0, lambda: self.status.configure(text=f"Téléchargement : {pct}%"))

        def done(path):
            if path:
                self.after(0, lambda: self.status.configure(text="Installation lancée. Fermeture..."))
                self.after(1500, self._quit)
            else:
                self.after(0, lambda: self.status.configure(text="Échec du téléchargement."))
                self.after(0, lambda: self.dl_btn.configure(state="normal", text="Réessayer"))

        updater.download_and_install(self.info.get("url", ""), on_progress=progress, on_done=done)

    def _quit(self):
        try:
            self.master.destroy()
        except Exception:
            pass