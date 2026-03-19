"""
Main application window.
Simple file picker → Analyze → Review → Generate.
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os

from processor.analyzer import analyze
from processor.writer   import write_output
from .review_window     import ReviewWindow
from .summary_window    import SummaryWindow


CLR_HDR   = "#1F497D"
CLR_WHITE = "#FFFFFF"
CLR_BG    = "#F4F6FA"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roster Unfucker 9000")
        self.geometry("600x380")
        self.resizable(False, False)
        self.configure(bg=CLR_BG)

        self._filepath  = tk.StringVar()
        self._status    = tk.StringVar(value="Select a roster file to get started.")
        self._headers   = None
        self._rows      = None
        self._issues    = None

        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Header banner ─────────────────────────────────────────────────────
        banner = tk.Frame(self, bg=CLR_HDR, pady=18)
        banner.pack(fill="x")

        tk.Label(
            banner,
            text="Roster Unfucker 9000",
            bg=CLR_HDR, fg=CLR_WHITE,
            font=("Segoe UI", 22, "bold"),
        ).pack()

        tk.Label(
            banner,
            text="Review · Standardize · Correct",
            bg=CLR_HDR, fg="#AABBDD",
            font=("Segoe UI", 10),
        ).pack()

        # ── File picker ───────────────────────────────────────────────────────
        pick_frame = tk.Frame(self, bg=CLR_BG, pady=28)
        pick_frame.pack(fill="x", padx=40)

        tk.Label(
            pick_frame,
            text="Step 1 — Select your roster spreadsheet (.xlsx)",
            bg=CLR_BG, fg="#333333",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")

        file_row = tk.Frame(pick_frame, bg=CLR_BG, pady=6)
        file_row.pack(fill="x")

        self._file_entry = tk.Entry(
            file_row,
            textvariable=self._filepath,
            font=("Segoe UI", 10),
            width=48,
            state="readonly",
            relief="solid",
            bd=1,
        )
        self._file_entry.pack(side="left", ipady=5)

        tk.Button(
            file_row,
            text="Browse…",
            command=self._browse,
            bg="#444444", fg=CLR_WHITE,
            font=("Segoe UI", 10), relief="flat",
            padx=12, pady=6, cursor="hand2",
        ).pack(side="left", padx=(8, 0))

        # ── Analyze button ────────────────────────────────────────────────────
        tk.Label(
            self,
            text="Step 2 — Analyze the roster for issues",
            bg=CLR_BG, fg="#333333",
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", padx=40)

        self._analyze_btn = tk.Button(
            self,
            text="Analyze Roster",
            command=self._start_analysis,
            bg=CLR_HDR, fg=CLR_WHITE,
            font=("Segoe UI", 12, "bold"),
            relief="flat", padx=24, pady=10,
            cursor="hand2", state="disabled",
        )
        self._analyze_btn.pack(pady=12)

        # ── Progress bar (hidden until needed) ───────────────────────────────
        self._progress = ttk.Progressbar(self, mode="indeterminate", length=300)

        # ── Status label ──────────────────────────────────────────────────────
        tk.Label(
            self,
            textvariable=self._status,
            bg=CLR_BG, fg="#555555",
            font=("Segoe UI", 9),
            wraplength=520,
        ).pack(pady=(4, 0))

        # ── Footer ────────────────────────────────────────────────────────────
        tk.Label(
            self,
            text="The original file will never be modified.",
            bg=CLR_BG, fg="#999999",
            font=("Segoe UI", 8, "italic"),
        ).pack(side="bottom", pady=8)

    # ─────────────────────────────────────────────────────────────────────────
    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select roster spreadsheet",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
        )
        if path:
            self._filepath.set(path)
            self._analyze_btn.configure(state="normal")
            self._status.set(f"Ready to analyze: {os.path.basename(path)}")

    # ─────────────────────────────────────────────────────────────────────────
    def _start_analysis(self):
        path = self._filepath.get()
        if not path:
            messagebox.showwarning("No file selected", "Please select a roster file first.")
            return

        self._analyze_btn.configure(state="disabled")
        self._status.set("Analyzing roster — please wait…")
        self._progress.pack(pady=4)
        self._progress.start(10)

        def _run():
            try:
                headers, rows, issues = analyze(path)
                self.after(0, lambda: self._analysis_done(headers, rows, issues))
            except Exception as exc:
                self.after(0, lambda: self._analysis_error(str(exc)))

        threading.Thread(target=_run, daemon=True).start()

    # ─────────────────────────────────────────────────────────────────────────
    def _analysis_done(self, headers, rows, issues):
        self._progress.stop()
        self._progress.pack_forget()
        self._analyze_btn.configure(state="normal")

        self._headers = headers
        self._rows    = rows
        self._issues  = issues

        n_fix   = sum(1 for i in issues if i.issue_type.value == "auto_fix")
        n_rev   = sum(1 for i in issues if i.issue_type.value == "needs_review")
        n_miss  = sum(1 for i in issues if i.issue_type.value == "missing_data")
        total   = len(issues)

        if total == 0:
            self._status.set("No issues found — this roster looks clean!")
        else:
            self._status.set(
                f"Found {total} item{'s' if total!=1 else ''}: "
                f"{n_fix} suggested fix{'es' if n_fix!=1 else ''}, "
                f"{n_rev} to review, "
                f"{n_miss} missing. "
                "Opening review window…"
            )
            self.after(300, self._open_review)

    def _analysis_error(self, msg):
        self._progress.stop()
        self._progress.pack_forget()
        self._analyze_btn.configure(state="normal")
        self._status.set("Error during analysis — see details below.")
        messagebox.showerror(
            "Analysis Error",
            f"Something went wrong while reading the file:\n\n{msg}\n\n"
            "Make sure the file is not open in Excel and try again.",
        )

    # ─────────────────────────────────────────────────────────────────────────
    def _open_review(self):
        ReviewWindow(self, self._issues, on_generate=self._generate)

    # ─────────────────────────────────────────────────────────────────────────
    def _generate(self):
        self._status.set("Generating new roster file…")
        self._progress.pack(pady=4)
        self._progress.start(10)

        path    = self._filepath.get()
        headers = self._headers
        rows    = list(self._rows)  # copy so we can mutate
        issues  = self._issues

        def _run():
            try:
                out = write_output(path, headers, rows, issues)
                self.after(0, lambda: self._generate_done(out))
            except Exception as exc:
                self.after(0, lambda: self._generate_error(str(exc)))

        threading.Thread(target=_run, daemon=True).start()

    def _generate_done(self, out_path):
        self._progress.stop()
        self._progress.pack_forget()
        self._status.set("Done! New roster file created.")
        SummaryWindow(self, out_path, self._issues)

    def _generate_error(self, msg):
        self._progress.stop()
        self._progress.pack_forget()
        self._status.set("Error generating file.")
        messagebox.showerror(
            "Generation Error",
            f"Could not write the output file:\n\n{msg}",
        )
