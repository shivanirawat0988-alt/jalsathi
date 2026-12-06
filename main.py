"""
main.py
Jalsathi - Water Resources Monitoring System
A college mini-project built with Python (Tkinter GUI, MySQL storage).

Run with:  python main.py
"""

import tkinter as tk
from tkinter import ttk, messagebox

import mysql.connector

import db
from analyzer import evaluate, SAFE, CAUTION, CRITICAL

# ---- Water theme palette ----
DEEP = "#0B2E4A"        # header
OCEAN = "#0E6BA8"       # primary
TEAL = "#14A3A3"        # secondary accent
LIGHT = "#E6F4F8"       # tints / table headings
BG = "#F3FAFC"          # window background
AMBER = "#F2A541"       # thin accent line
INK = "#14303F"
MUTED = "#5F7B8A"

STATUS_FG = {SAFE: "#1E7F55", CAUTION: "#9A6200", CRITICAL: "#B3261E"}
STATUS_BG = {SAFE: "#E3F5EC", CAUTION: "#FFF3DC", CRITICAL: "#FBE4E4"}

SOURCE_TYPES = ["River", "Lake", "Reservoir", "Well", "Borewell", "Pond", "Canal"]


def parse_float(text, name, low, high):
    try:
        value = float(text.strip())
    except ValueError:
        raise ValueError(f"{name} must be a number.")
    if not (low <= value <= high):
        raise ValueError(f"{name} should be between {low} and {high}.")
    return value


class JalsathiApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Jalsathi - Water Resources Monitoring System")
        self.geometry("1100x700")
        self.minsize(980, 620)
        self.configure(bg=BG)

        self.sources = []        # list of source dicts
        self.history_rows = []   # rows currently shown in the History tab

        self._build_style()
        self._build_header()

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(10, 4))
        self.dash_tab = ttk.Frame(self.notebook, padding=12)
        self.add_tab = ttk.Frame(self.notebook, padding=18)
        self.hist_tab = ttk.Frame(self.notebook, padding=12)
        self.src_tab = ttk.Frame(self.notebook, padding=18)
        self.notebook.add(self.dash_tab, text="  Dashboard  ")
        self.notebook.add(self.add_tab, text="  Add Reading  ")
        self.notebook.add(self.hist_tab, text="  History & Trend  ")
        self.notebook.add(self.src_tab, text="  Water Sources  ")

        self._build_dashboard(self.dash_tab)
        self._build_add_reading(self.add_tab)
        self._build_history(self.hist_tab)
        self._build_sources(self.src_tab)

        tk.Label(
            self,
            text="Thresholds are simplified demo limits (based on BIS IS 10500) - "
                 "not for real public-health decisions.",
            bg=BG, fg=MUTED, font=("Segoe UI", 8),
        ).pack(pady=(0, 6))

        self._load_data()

    # ------------------------------------------------------------------
    # Styling / header
    # ------------------------------------------------------------------
    def _build_style(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(12, 6),
                    background=LIGHT, foreground=OCEAN)
        s.map("TNotebook.Tab", background=[("selected", OCEAN)],
              foreground=[("selected", "white")])
        s.configure("TButton", font=("Segoe UI", 10), padding=6)
        s.configure("Accent.TButton", font=("Segoe UI", 10, "bold"),
                    background=OCEAN, foreground="white")
        s.map("Accent.TButton", background=[("active", "#1280C6")])
        s.configure("Treeview", font=("Segoe UI", 10), rowheight=28,
                    background="white", fieldbackground="white")
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                    background=LIGHT, foreground=OCEAN)
        s.map("Treeview", background=[("selected", OCEAN)],
              foreground=[("selected", "white")])

    def _build_header(self):
        header = tk.Frame(self, bg=DEEP)
        header.pack(fill="x")
        tk.Label(header, text="\U0001F4A7  Jalsathi", bg=DEEP, fg="white",
                 font=("Cambria", 22, "bold")).pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(header, text="Water Resources Monitoring System", bg=DEEP,
                 fg="#9FD3E6", font=("Segoe UI", 10)).pack(anchor="w", padx=22, pady=(0, 12))
        tk.Frame(self, bg=AMBER, height=3).pack(fill="x")

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------
    def _load_data(self):
        try:
            db.init_db()
            self.refresh_all()
        except mysql.connector.Error as e:
            messagebox.showerror(
                "Database error",
                f"Could not connect to MySQL:\n\n{e}\n\n"
                "Check that the MySQL server is running and that the user/password "
                "in db.py (DB_CONFIG) are correct.",
            )
            self.destroy()
            raise SystemExit(1)

    def refresh_all(self):
        self.sources = db.get_sources()
        names = [s["name"] for s in self.sources]
        for combo in (self.add_source_box, self.hist_source_box):
            combo["values"] = names
        if names:
            if not self.add_source_var.get() in names:
                self.add_source_var.set(names[0])
            if not self.hist_source_var.get() in names:
                self.hist_source_var.set(names[0])
        else:
            self.add_source_var.set("")
            self.hist_source_var.set("")
        self.refresh_dashboard()
        self.refresh_history()
        self.refresh_sources_list()

    def _source_id(self, name):
        for s in self.sources:
            if s["name"] == name:
                return s["id"]
        return None

    # ------------------------------------------------------------------
    # Dashboard tab
    # ------------------------------------------------------------------
    def _build_dashboard(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        # Summary cards
        cards = ttk.Frame(parent)
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.card_vars = {}
        specs = [("Total", "total", OCEAN, LIGHT), (SAFE, SAFE, STATUS_FG[SAFE], STATUS_BG[SAFE]),
                 (CAUTION, CAUTION, STATUS_FG[CAUTION], STATUS_BG[CAUTION]),
                 (CRITICAL, CRITICAL, STATUS_FG[CRITICAL], STATUS_BG[CRITICAL])]
        for i, (label, key, fg, bg) in enumerate(specs):
            cards.columnconfigure(i, weight=1)
            box = tk.Frame(cards, bg=bg, padx=14, pady=8)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))
            var = tk.StringVar(value="0")
            self.card_vars[key] = var
            tk.Label(box, textvariable=var, bg=bg, fg=fg,
                     font=("Cambria", 24, "bold")).pack(anchor="w")
            tk.Label(box, text=label + (" sources" if key == "total" else ""),
                     bg=bg, fg=fg, font=("Segoe UI", 10)).pack(anchor="w")

        # Table
        cols = ("name", "type", "location", "level", "ph", "turb", "tds", "status", "updated")
        self.dash_tree = ttk.Treeview(parent, columns=cols, show="headings", height=10)
        heads = {"name": "Source", "type": "Type", "location": "Location",
                 "level": "Level %", "ph": "pH", "turb": "Turbidity (NTU)",
                 "tds": "TDS (mg/L)", "status": "Status", "updated": "Last Updated"}
        widths = {"name": 170, "type": 80, "location": 190, "level": 70, "ph": 55,
                  "turb": 110, "tds": 85, "status": 80, "updated": 130}
        for c in cols:
            self.dash_tree.heading(c, text=heads[c])
            self.dash_tree.column(c, width=widths[c],
                                  anchor="w" if c in ("name", "location") else "center")
        for status in (SAFE, CAUTION, CRITICAL):
            self.dash_tree.tag_configure(status, background=STATUS_BG[status],
                                         foreground=STATUS_FG[status])
        self.dash_tree.tag_configure("none", foreground=MUTED)
        self.dash_tree.grid(row=1, column=0, sticky="nsew")
        sb = ttk.Scrollbar(parent, orient="vertical", command=self.dash_tree.yview)
        self.dash_tree.configure(yscrollcommand=sb.set)
        sb.grid(row=1, column=1, sticky="ns")

        # Alerts
        alert_frame = ttk.LabelFrame(parent, text=" Active Alerts ", padding=8)
        alert_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.alert_text = tk.Text(alert_frame, height=6, wrap="word", bg="white",
                                  relief="flat", font=("Segoe UI", 10), state="disabled")
        self.alert_text.pack(fill="both", expand=True)
        self.alert_text.tag_configure(CRITICAL, foreground=STATUS_FG[CRITICAL],
                                      font=("Segoe UI", 10, "bold"))
        self.alert_text.tag_configure(CAUTION, foreground=STATUS_FG[CAUTION],
                                      font=("Segoe UI", 10, "bold"))
        self.alert_text.tag_configure("ok", foreground=STATUS_FG[SAFE])

    def refresh_dashboard(self):
        rows = db.get_latest_readings()
        self.dash_tree.delete(*self.dash_tree.get_children())
        counts = {SAFE: 0, CAUTION: 0, CRITICAL: 0}
        alerts = []

        for r in rows:
            if r["recorded_at"] is None:
                self.dash_tree.insert("", "end", tags=("none",), values=(
                    r["name"], r["type"], r["location"] or "", "-", "-", "-", "-",
                    "No data", "-"))
                continue
            status, issues = evaluate(r)
            counts[status] += 1
            self.dash_tree.insert("", "end", tags=(status,), values=(
                r["name"], r["type"], r["location"] or "",
                f"{r['level_pct']:.1f}", f"{r['ph']:.2f}", f"{r['turbidity']:.1f}",
                f"{r['tds']:.0f}", status, r["recorded_at"].strftime("%d %b %Y %H:%M")))
            if issues:
                alerts.append((status, r["name"], issues))

        self.card_vars["total"].set(str(len(rows)))
        for key in counts:
            self.card_vars[key].set(str(counts[key]))

        # Alerts: critical first
        alerts.sort(key=lambda a: 0 if a[0] == CRITICAL else 1)
        self.alert_text.configure(state="normal")
        self.alert_text.delete("1.0", "end")
        if not alerts:
            self.alert_text.insert("end", "All monitored sources are within safe limits.", "ok")
        for status, name, issues in alerts:
            self.alert_text.insert("end", f"[{status.upper()}] {name}: ", status)
            self.alert_text.insert("end", "; ".join(issues) + "\n")
        self.alert_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # Add Reading tab
    # ------------------------------------------------------------------
    def _build_add_reading(self, parent):
        form = ttk.Frame(parent)
        form.grid(row=0, column=0, sticky="nw")

        ttk.Label(form, text="Water Source").grid(row=0, column=0, sticky="w", pady=(0, 2))
        self.add_source_var = tk.StringVar()
        self.add_source_box = ttk.Combobox(form, textvariable=self.add_source_var,
                                           state="readonly", width=34)
        self.add_source_box.grid(row=1, column=0, sticky="w", pady=(0, 12))

        self.reading_vars = {}
        fields = [("level_pct", "Water level (% of capacity)", "50"),
                  ("ph", "pH (0 - 14)", "7.5"),
                  ("turbidity", "Turbidity (NTU)", "3"),
                  ("tds", "TDS (mg/L)", "300"),
                  ("temperature", "Temperature (°C)", "25")]
        row = 2
        for key, label, default in fields:
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=(0, 2))
            var = tk.StringVar(value=default)
            self.reading_vars[key] = var
            ttk.Entry(form, textvariable=var, width=36).grid(
                row=row + 1, column=0, sticky="w", pady=(0, 12))
            row += 2

        ttk.Button(form, text="Save Reading", style="Accent.TButton",
                   command=self.on_save_reading).grid(row=row, column=0, sticky="ew", pady=(4, 0))

        # Result panel
        self.result_box = tk.Frame(parent, bg=LIGHT, padx=20, pady=16)
        self.result_box.grid(row=0, column=1, sticky="nw", padx=40)
        self.result_title = tk.Label(self.result_box, text="Result will appear here",
                                     bg=LIGHT, fg=OCEAN, font=("Cambria", 16, "bold"))
        self.result_title.pack(anchor="w")
        self.result_body = tk.Label(self.result_box, text="Enter a reading and click Save.",
                                    bg=LIGHT, fg=INK, font=("Segoe UI", 10),
                                    justify="left", wraplength=380)
        self.result_body.pack(anchor="w", pady=(8, 0))

    def on_save_reading(self):
        name = self.add_source_var.get()
        sid = self._source_id(name)
        if sid is None:
            messagebox.showinfo("Add reading", "Please add a water source first.")
            return
        try:
            v = {
                "level_pct": parse_float(self.reading_vars["level_pct"].get(), "Water level", 0, 100),
                "ph": parse_float(self.reading_vars["ph"].get(), "pH", 0, 14),
                "turbidity": parse_float(self.reading_vars["turbidity"].get(), "Turbidity", 0, 1000),
                "tds": parse_float(self.reading_vars["tds"].get(), "TDS", 0, 50000),
                "temperature": parse_float(self.reading_vars["temperature"].get(),
                                           "Temperature", -5, 60),
            }
        except ValueError as e:
            messagebox.showerror("Invalid input", str(e))
            return

        try:
            db.add_reading(sid, v["level_pct"], v["ph"], v["turbidity"],
                           v["tds"], v["temperature"])
        except mysql.connector.Error as e:
            messagebox.showerror("Database error", str(e))
            return

        status, issues = evaluate(v)
        self.result_box.configure(bg=STATUS_BG[status])
        self.result_title.configure(text=f"{name}: {status}", bg=STATUS_BG[status],
                                    fg=STATUS_FG[status])
        body = "All parameters are within safe limits." if not issues else "\n".join(
            "• " + i for i in issues)
        self.result_body.configure(text=body, bg=STATUS_BG[status])

        self.refresh_dashboard()
        self.refresh_history()

    # ------------------------------------------------------------------
    # History & Trend tab
    # ------------------------------------------------------------------
    def _build_history(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(2, weight=1)

        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(top, text="Source:").pack(side="left")
        self.hist_source_var = tk.StringVar()
        self.hist_source_box = ttk.Combobox(top, textvariable=self.hist_source_var,
                                            state="readonly", width=34)
        self.hist_source_box.pack(side="left", padx=8)
        self.hist_source_box.bind("<<ComboboxSelected>>", lambda e: self.refresh_history())

        # Trend chart (drawn on a Canvas - no extra libraries needed)
        self.chart = tk.Canvas(parent, height=200, bg="white", highlightthickness=1,
                               highlightbackground="#CFE3EA")
        self.chart.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.chart.bind("<Configure>", lambda e: self._draw_chart())

        cols = ("time", "level", "ph", "turb", "tds", "temp", "status")
        self.hist_tree = ttk.Treeview(parent, columns=cols, show="headings", height=8)
        heads = {"time": "Recorded At", "level": "Level %", "ph": "pH",
                 "turb": "Turbidity", "tds": "TDS", "temp": "Temp (°C)", "status": "Status"}
        for c in cols:
            self.hist_tree.heading(c, text=heads[c])
            self.hist_tree.column(c, width=120, anchor="center")
        for status in (SAFE, CAUTION, CRITICAL):
            self.hist_tree.tag_configure(status, background=STATUS_BG[status],
                                         foreground=STATUS_FG[status])
        self.hist_tree.grid(row=2, column=0, sticky="nsew")
        sb = ttk.Scrollbar(parent, orient="vertical", command=self.hist_tree.yview)
        self.hist_tree.configure(yscrollcommand=sb.set)
        sb.grid(row=2, column=1, sticky="ns")

    def refresh_history(self):
        self.hist_tree.delete(*self.hist_tree.get_children())
        sid = self._source_id(self.hist_source_var.get())
        self.history_rows = db.get_readings(sid) if sid else []
        for r in self.history_rows:
            status, _ = evaluate(r)
            self.hist_tree.insert("", "end", tags=(status,), values=(
                r["recorded_at"].strftime("%d %b %Y %H:%M"), f"{r['level_pct']:.1f}",
                f"{r['ph']:.2f}", f"{r['turbidity']:.1f}", f"{r['tds']:.0f}",
                f"{r['temperature']:.1f}", status))
        self._draw_chart()

    def _draw_chart(self):
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 50 or h < 50:
            return
        left, right, top, bottom = 48, 20, 26, 28
        c.create_text(left, 10, text="Water level trend (%)", anchor="w",
                      fill=OCEAN, font=("Segoe UI", 10, "bold"))

        # horizontal grid + y labels (0 - 100 %)
        for pct in (0, 25, 50, 75, 100):
            y = top + (h - top - bottom) * (1 - pct / 100)
            c.create_line(left, y, w - right, y, fill="#E3EEF2")
            c.create_text(left - 6, y, text=str(pct), anchor="e", fill=MUTED,
                          font=("Segoe UI", 8))

        data = list(reversed(self.history_rows))   # oldest -> newest
        if not data:
            c.create_text(w / 2, h / 2, text="No readings for this source yet.",
                          fill=MUTED, font=("Segoe UI", 10))
            return

        n = len(data)
        pts = []
        for i, r in enumerate(data):
            x = left + (w - left - right) * (i / (n - 1) if n > 1 else 0.5)
            y = top + (h - top - bottom) * (1 - r["level_pct"] / 100)
            pts.append((x, y))
        if n > 1:
            c.create_line(*[v for p in pts for v in p], fill=OCEAN, width=2, smooth=True)
        for (x, y), r in zip(pts, data):
            status, _ = evaluate(r)
            c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=STATUS_FG[status], outline="white")

        # first / last date labels
        c.create_text(pts[0][0], h - 12, text=data[0]["recorded_at"].strftime("%d %b"),
                      fill=MUTED, font=("Segoe UI", 8), anchor="w")
        if n > 1:
            c.create_text(pts[-1][0], h - 12, text=data[-1]["recorded_at"].strftime("%d %b"),
                          fill=MUTED, font=("Segoe UI", 8), anchor="e")

    # ------------------------------------------------------------------
    # Water Sources tab
    # ------------------------------------------------------------------
    def _build_sources(self, parent):
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(0, weight=1)

        form = ttk.LabelFrame(parent, text=" Add New Source ", padding=14)
        form.grid(row=0, column=0, sticky="nw", padx=(0, 20))

        self.new_name = tk.StringVar()
        self.new_type = tk.StringVar(value=SOURCE_TYPES[0])
        self.new_loc = tk.StringVar()

        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.new_name, width=30).grid(row=1, column=0, pady=(0, 10))
        ttk.Label(form, text="Type").grid(row=2, column=0, sticky="w")
        ttk.Combobox(form, textvariable=self.new_type, values=SOURCE_TYPES,
                     state="readonly", width=27).grid(row=3, column=0, pady=(0, 10), sticky="w")
        ttk.Label(form, text="Location").grid(row=4, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.new_loc, width=30).grid(row=5, column=0, pady=(0, 12))
        ttk.Button(form, text="+ Add Source", style="Accent.TButton",
                   command=self.on_add_source).grid(row=6, column=0, sticky="ew")

        right = ttk.Frame(parent)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        self.src_tree = ttk.Treeview(right, columns=("name", "type", "location"),
                                     show="headings", selectmode="browse")
        for c, t, w in (("name", "Name", 210), ("type", "Type", 100), ("location", "Location", 240)):
            self.src_tree.heading(c, text=t)
            self.src_tree.column(c, width=w)
        self.src_tree.grid(row=0, column=0, sticky="nsew")
        ttk.Button(right, text="Delete Selected Source",
                   command=self.on_delete_source).grid(row=1, column=0, sticky="w", pady=(8, 0))

    def refresh_sources_list(self):
        self.src_tree.delete(*self.src_tree.get_children())
        for s in self.sources:
            self.src_tree.insert("", "end", iid=str(s["id"]),
                                 values=(s["name"], s["type"], s["location"] or ""))

    def on_add_source(self):
        name = self.new_name.get().strip()
        if not name:
            messagebox.showerror("Missing name", "Please enter a name for the source.")
            return
        try:
            db.add_source(name, self.new_type.get(), self.new_loc.get().strip())
        except mysql.connector.IntegrityError:
            messagebox.showerror("Duplicate", f"A source named '{name}' already exists.")
            return
        except mysql.connector.Error as e:
            messagebox.showerror("Database error", str(e))
            return
        self.new_name.set("")
        self.new_loc.set("")
        self.refresh_all()

    def on_delete_source(self):
        sel = self.src_tree.selection()
        if not sel:
            messagebox.showinfo("Delete", "Please select a source to delete first.")
            return
        name = self.src_tree.item(sel[0], "values")[0]
        if messagebox.askyesno("Confirm delete",
                               f"Delete '{name}' and ALL its readings? This cannot be undone."):
            try:
                db.delete_source(int(sel[0]))
            except mysql.connector.Error as e:
                messagebox.showerror("Database error", str(e))
                return
            self.refresh_all()


if __name__ == "__main__":
    app = JalsathiApp()
    app.mainloop()
