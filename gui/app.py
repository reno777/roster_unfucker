"""
Main application window.

User flow:
  1. Pick an .xlsx file with Browse
  2. Click "Analyze Roster" — runs in a background thread
  3. ReviewWindow opens for accept/reject decisions
  4. SummaryWindow shows results after file generation
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import os

from processor.analyzer import analyze
from processor.writer   import write_output
from .review_window     import ReviewWindow
from .summary_window    import SummaryWindow
from .theme             import (
    apply_theme,
    APP_BG, CARD_BG, HEADER_BG, HEADER_FG, HEADER_SUB,
    TEXT_MAIN, TEXT_MUTED, TEXT_LINK,
    BTN_PRIMARY, BTN_PRIMARY_FG, BTN_NEUTRAL, BTN_NEUTRAL_FG,
    BORDER,
)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roster Unfucker 9000")
        self.geometry("640x400")
        self.resizable(False, False)
        self.configure(bg=APP_BG)

        apply_theme(self)

        # State
        self._filepath = tk.StringVar()
        self._status   = tk.StringVar(value="Select a roster file to get started.")
        self._headers  = None
        self._rows     = None
        self._issues   = None

        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Header banner ─────────────────────────────────────────────────────
        banner = tk.Frame(self, bg=HEADER_BG, pady=20)
        banner.pack(fill="x")

        tk.Label(
            banner,
            text="Roster Unfucker 9000",
            bg=HEADER_BG, fg=HEADER_FG,
            font=("Segoe UI", 20, "bold"),
        ).pack()

        tk.Label(
            banner,
            text="Review  ·  Standardize  ·  Correct",
            bg=HEADER_BG, fg=HEADER_SUB,
            font=("Segoe UI", 9),
        ).pack(pady=(2, 0))

        # ── Main content card ─────────────────────────────────────────────────
        card = tk.Frame(self, bg=CARD_BG, bd=0, relief="flat",
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="both", expand=True, padx=28, pady=20)

        # ── Step 1: file picker ───────────────────────────────────────────────
        step1 = tk.Frame(card, bg=CARD_BG)
        step1.pack(fill="x", padx=24, pady=(22, 0))

        tk.Label(
            step1,
            text="Step 1 — Select your roster spreadsheet (.xlsx)",
            bg=CARD_BG, fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        file_row = tk.Frame(step1, bg=CARD_BG)
        file_row.pack(fill="x", pady=(8, 0))

        self._file_entry = tk.Entry(
            file_row,
            textvariable=self._filepath,
            font=("Segoe UI", 10),
            fg=TEXT_LINK,
            state="readonly",
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self._file_entry.pack(side="left", fill="x", expand=True, ipady=5)

        tk.Button(
            file_row,
            text="Browse…",
            command=self._browse,
            bg=BTN_NEUTRAL, fg=BTN_NEUTRAL_FG,
            font=("Segoe UI", 9, "bold"),
            relief="flat", bd=0,
            padx=14, pady=6,
            cursor="hand2",
            activebackground="#4A5568",
            activeforeground=BTN_NEUTRAL_FG,
        ).pack(side="left", padx=(8, 0))

        # ── Divider ───────────────────────────────────────────────────────────
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x", padx=24, pady=18)

        # ── Step 2: analyze ───────────────────────────────────────────────────
        step2 = tk.Frame(card, bg=CARD_BG)
        step2.pack(fill="x", padx=24)

        tk.Label(
            step2,
            text="Step 2 — Analyze for issues and generate a corrected file",
            bg=CARD_BG, fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self._analyze_btn = tk.Button(
            step2,
            text="  Analyze Roster  ▶",
            command=self._start_analysis,
            bg=BTN_PRIMARY, fg=BTN_PRIMARY_FG,
            font=("Segoe UI", 11, "bold"),
            relief="flat", bd=0,
            padx=20, pady=9,
            cursor="hand2",
            state="disabled",
            activebackground="#1D4ED8",
            activeforeground=BTN_PRIMARY_FG,
        )
        self._analyze_btn.pack(anchor="w", pady=(12, 0))

        # ── Progress bar (hidden until analysis starts) ───────────────────────
        self._progress = ttk.Progressbar(card, mode="indeterminate", length=400)

        # ── Status label ──────────────────────────────────────────────────────
        self._status_lbl = tk.Label(
            card,
            textvariable=self._status,
            bg=CARD_BG, fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            wraplength=560,
            justify="left",
        )
        self._status_lbl.pack(anchor="w", padx=24, pady=(10, 0))

        # ── Footer ────────────────────────────────────────────────────────────
        tk.Label(
            self,
            text="Your original file is never modified.",
            bg=APP_BG, fg=TEXT_MUTED,
            font=("Segoe UI", 8, "italic"),
        ).pack(side="bottom", pady=6)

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
        self._progress.pack(anchor="w", padx=24, pady=(8, 0))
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

        n_fix  = sum(1 for i in issues if i.issue_type.value == "auto_fix")
        n_rev  = sum(1 for i in issues if i.issue_type.value == "needs_review")
        n_miss = sum(1 for i in issues if i.issue_type.value == "missing_data")
        total  = len(issues)

        if total == 0:
            self._status.set("No issues found — this roster looks clean!")
        else:
            self._status.set(
                f"Found {total} item{'s' if total != 1 else ''}: "
                f"{n_fix} suggested fix{'es' if n_fix != 1 else ''}, "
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
        self._progress.pack(anchor="w", padx=24, pady=(8, 0))
        self._progress.start(10)

        path    = self._filepath.get()
        headers = self._headers
        rows    = list(self._rows)   # copy so writer can mutate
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
        messagebox.showerror("Generation Error", f"Could not write the output file:\n\n{msg}")
