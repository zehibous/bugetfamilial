import customtkinter as ctk
from tkinter import messagebox, filedialog
import csv
import calendar

import database as db
import utils
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class ReportsPage(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(5, 8))
        ctk.CTkLabel(hdr, text="Rapports", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(hdr, text="Exporter CSV", command=self._export).pack(side="right", padx=4)
        ctk.CTkButton(hdr, text="Exporter résumé", command=self._export_summary).pack(side="right", padx=4)

        # Period filter
        filt = ctk.CTkFrame(self, corner_radius=12)
        filt.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(filt, text="Du").pack(side="left", padx=6)
        self.start_e = ctk.CTkEntry(filt, placeholder_text="AAAA-MM-JJ", width=120)
        self.start_e.pack(side="left", padx=6)
        ctk.CTkLabel(filt, text="Au").pack(side="left", padx=6)
        self.end_e = ctk.CTkEntry(filt, placeholder_text="AAAA-MM-JJ", width=120)
        self.end_e.pack(side="left", padx=6)
        ctk.CTkButton(filt, text="Appliquer", command=self.refresh).pack(side="left", padx=6)
        ctk.CTkButton(filt, text="Ce mois", fg_color="gray40", command=self._this_month).pack(side="left", padx=6)
        ctk.CTkButton(filt, text="Cette année", fg_color="gray40", command=self._this_year).pack(side="left", padx=6)

        self.container = ctk.CTkScrollableFrame(self, corner_radius=12)
        self.container.grid(row=2, column=0, sticky="nsew")
        self.container.grid_columnconfigure(0, weight=1)

        self._this_month()
        self.refresh()

    def _this_month(self):
        m = utils.month_now()
        y, mo = m.split("-")
        last = calendar.monthrange(int(y), int(mo))[1]
        self.start_e.delete(0, "end")
        self.start_e.insert(0, f"{m}-01")
        self.end_e.delete(0, "end")
        self.end_e.insert(0, f"{m}-{last:02d}")

    def _this_year(self):
        y = utils.month_now().split("-")[0]
        self.start_e.delete(0, "end")
        self.start_e.insert(0, f"{y}-01-01")
        self.end_e.delete(0, "end")
        self.end_e.insert(0, f"{y}-12-31")

    def refresh(self):
        for w in self.container.winfo_children():
            w.destroy()
        start = utils.parse_date(self.start_e.get().strip()) or self.start_e.get().strip()
        end = utils.parse_date(self.end_e.get().strip()) or self.end_e.get().strip()

        inc, exp = db.income_expense_totals(start, end)
        # Summary
        sf = ctk.CTkFrame(self.container, corner_radius=10)
        sf.pack(fill="x", padx=6, pady=6)
        sf.grid_columnconfigure((0, 1, 2, 3), weight=1)
        for i, (label, val, color) in enumerate([
            ("Revenus", inc, "#10B981"),
            ("Dépenses", exp, "#EF4444"),
            ("Épargne nette", inc - exp, "#8B5CF6"),
            ("Taux d'épargne", (inc - exp) / inc * 100 if inc else 0, "#3B82F6"),
        ]):
            ctk.CTkLabel(sf, text=label, text_color="gray", font=ctk.CTkFont(size=11))\
                .grid(row=0, column=i, padx=10, pady=(8, 0))
            txt = (f"{val:.1f} %" if label == "Taux d'épargne" else utils.money(val))
            ctk.CTkLabel(sf, text=txt, font=ctk.CTkFont(size=16, weight="bold"), text_color=color)\
                .grid(row=1, column=i, padx=10, pady=(0, 8))

        # Bar chart monthly
        cf = ctk.CTkFrame(self.container, corner_radius=10)
        cf.pack(fill="x", padx=6, pady=6)
        ctk.CTkLabel(cf, text="Évolution mensuelle", font=ctk.CTkFont(size=14, weight="bold"))\
            .pack(pady=(10, 0), padx=12, anchor="w")
        chart_container = ctk.CTkFrame(cf, fg_color="transparent")
        chart_container.pack(fill="both", expand=True, padx=8, pady=8)
        self._draw_line(chart_container)

        # Top categories
        cats = db.spending_by_category(start, end)
        cats = [c for c in cats if (c["total"] or 0) > 0]
        if cats:
            tf = ctk.CTkFrame(self.container, corner_radius=10)
            tf.pack(fill="x", padx=6, pady=6)
            ctk.CTkLabel(tf, text="Top dépenses par catégorie", font=ctk.CTkFont(size=14, weight="bold"))\
                .pack(pady=(10, 6), padx=12, anchor="w")
            for c in cats[:10]:
                row = ctk.CTkFrame(tf, fg_color="transparent")
                row.pack(fill="x", padx=12, pady=2)
                row.grid_columnconfigure(1, weight=1)
                ctk.CTkLabel(row, text=f"{c['icon']} {c['name']}", width=180, anchor="w").grid(row=0, column=0, sticky="w")
                bar = ctk.CTkProgressBar(row, progress_color=c["color"])
                bar.grid(row=0, column=1, padx=8, sticky="ew")
                mx = cats[0]["total"] if cats else 1
                bar.set((c["total"] or 0) / mx)
                ctk.CTkLabel(row, text=utils.money(c["total"]), width=100).grid(row=0, column=2, sticky="e")

    def _draw_line(self, container):
        for w in container.winfo_children():
            w.destroy()
        dark = ctk.get_appearance_mode() == "Dark"
        bg = "#1F2937" if dark else "#FFFFFF"
        fig = Figure(figsize=(8, 3.4), dpi=90)
        fig.patch.set_facecolor(bg)
        ax = fig.add_subplot(111)
        ax.set_facecolor(bg)
        txt = "#E5E7EB" if dark else "#111827"
        ax.tick_params(colors=txt, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#4B5563" if dark else "#D1D5DB")

        data = db.monthly_totals(12)
        labels = [d["m"] for d in data]
        incs = [d["income"] or 0 for d in data]
        exps = [d["expense"] or 0 for d in data]
        ax.plot(labels, incs, marker="o", color="#10B981", label="Revenus", linewidth=2)
        ax.plot(labels, exps, marker="o", color="#EF4444", label="Dépenses", linewidth=2)
        ax.fill_between(labels, incs, alpha=0.1, color="#10B981")
        ax.fill_between(labels, exps, alpha=0.1, color="#EF4444")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=7)
        ax.legend(fontsize=8, facecolor=bg, edgecolor="none", labelcolor=txt)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                           filetypes=[("CSV", "*.csv")],
                                           title="Exporter les transactions")
        if not path:
            return
        rows = db.list_transactions(limit=100000)
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Date", "Type", "Montant", "Compte", "Catégorie", "Description", "Bénéficiaire", "Tags"])
                for t in rows:
                    w.writerow([t["date"], t["type"], t["amount"], t.get("account_name"),
                                t.get("category_name"), t.get("description"), t.get("payee"), t.get("tags")])
            messagebox.showinfo("Export", f"Exporté vers {path}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def _export_summary(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                           filetypes=[("CSV", "*.csv")],
                                           title="Exporter le résumé par catégorie")
        if not path:
            return
        start = utils.parse_date(self.start_e.get().strip()) or self.start_e.get().strip()
        end = utils.parse_date(self.end_e.get().strip()) or self.end_e.get().strip()
        cats = db.spending_by_category(start, end)
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Catégorie", "Dépensé"])
                for c in cats:
                    w.writerow([c["name"], c["total"]])
            messagebox.showinfo("Export", f"Exporté vers {path}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))
