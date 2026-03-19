"""
Main application window.

User flow:
  1. Pick an .xlsx file with Browse
  2. Click Analyze Roster — runs in a background thread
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
    APP_BG, CARD_BG, BORDER,
    HEADER_BG, HEADER_FG, HEADER_SUB,
    TEXT_MAIN, TEXT_MUTED, TEXT_LINK,
    S_PRIMARY, S_NEUTRAL,
)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roster Unfucker 9000")
        self.geometry("660x430")
        self.resizable(False, False)
        self.configure(bg=HEADER_BG)   # Dark bg so the header bleeds edge-to-edge

        apply_theme(self)

        self._filepath = tk.StringVar()
        self._status   = tk.StringVar(value="Select a roster file to get started.")
        self._headers  = None
        self._rows     = None
        self._issues   = None

        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):

        # ── Header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=HEADER_BG)
        hdr.pack(fill="x")

        tk.Label(
            hdr,
            text="Roster Unfucker 9000",
            bg=HEADER_BG, fg=HEADER_FG,
            font=("Segoe UI", 22, "bold"),
            pady=18,
        ).pack()

        tk.Label(
            hdr,
            text="REVIEW  ·  STANDARDIZE  ·  CORRECT",
            bg=HEADER_BG, fg=HEADER_SUB,
            font=("Segoe UI", 8, "bold"),
            pady=0,
        ).pack()

        # Thin accent line under header
        tk.Frame(self, bg="#2563EB", height=3).pack(fill="x")

        # ── Body card ─────────────────────────────────────────────────────────
        body = tk.Frame(self, bg=APP_BG)
        body.pack(fill="both", expand=True)

        card = tk.Frame(body, bg=CARD_BG,
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="both", expand=True, padx=30, pady=24)

        # ── Step 1 ────────────────────────────────────────────────────────────
        self._build_step_header(card, "1", "Select your roster spreadsheet (.xlsx)")

        file_row = tk.Frame(card, bg=CARD_BG)
        file_row.pack(fill="x", padx=20, pady=(6, 0))

        self._file_entry = tk.Entry(
            file_row,
            textvariable=self._filepath,
            font=("Segoe UI", 10),
            fg=TEXT_LINK,
            readonlybackground="#F8FAFC",
            state="readonly",
            relief="solid",
            bd=1,
        )
        self._file_entry.pack(side="left", fill="x", expand=True, ipady=6)

        # ttk.Button renders correctly on macOS; tk.Button often ignores colors
        self._browse_btn = ttk.Button(
            file_row,
            text="Browse…",
            style=S_NEUTRAL,
            command=self._browse,
        )
        self._browse_btn.pack(side="left", padx=(8, 0))

        # ── Divider ───────────────────────────────────────────────────────────
        tk.Frame(card, bg=BORDER, height=1).pack(fill="x", padx=20, pady=20)

        # ── Step 2 ────────────────────────────────────────────────────────────
        self._build_step_header(card, "2", "Review issues and generate a corrected file")

        btn_row = tk.Frame(card, bg=CARD_BG)
        btn_row.pack(anchor="w", padx=20, pady=(10, 0))

        self._analyze_btn = ttk.Button(
            btn_row,
            text="Analyze Roster  ▶",
            style=S_PRIMARY,
            command=self._start_analysis,
            state="disabled",
        )
        self._analyze_btn.pack(side="left")

        # Progress bar — hidden until analysis/generation starts
        self._progress = ttk.Progressbar(card, mode="indeterminate", length=440)

        # Status message
        tk.Label(
            card,
            textvariable=self._status,
            bg=CARD_BG, fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            wraplength=560,
            justify="left",
        ).pack(anchor="w", padx=20, pady=(12, 0))

        # ── Footer ────────────────────────────────────────────────────────────
        tk.Label(
            body,
            text="Your original file is never modified.",
            bg=APP_BG, fg=TEXT_MUTED,
            font=("Segoe UI", 8, "italic"),
        ).pack(side="bottom", pady=(0, 8))

    # ─────────────────────────────────────────────────────────────────────────
    def _build_step_header(self, parent: tk.Frame, number: str, label: str):
        """Render a numbered step label:  [ 1 ]  Label text."""
        row = tk.Frame(parent, bg=CARD_BG)
        row.pack(fill="x", padx=20, pady=(0, 0))

        # Numbered badge
        tk.Label(
            row,
            text=f" {number} ",
            bg="#1D4ED8", fg="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 8))

        tk.Label(
            row,
            text=label,
            bg=CARD_BG, fg=TEXT_MAIN,
            font=("Segoe UI", 10, "bold"),
        ).pack(side="left")

    # ─────────────────────────────────────────────────────────────────────────
    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select roster spreadsheet",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
        )
        if path:
            self._filepath.set(path)
            self._analyze_btn.configure(state="normal")
            self._status.set(f"Ready:  {os.path.basename(path)}")

    # ─────────────────────────────────────────────────────────────────────────
    def _start_analysis(self):
        path = self._filepath.get()
        if not path:
            messagebox.showwarning("No file selected", "Please select a roster file first.")
            return

        self._analyze_btn.configure(state="disabled")
        self._status.set("Analyzing roster — please wait…")
        self._progress.pack(anchor="w", padx=20, pady=(10, 0))
        self._progress.start(10)

        def _run():
            try:
                h, r, i = analyze(path)
                self.after(0, lambda: self._analysis_done(h, r, i))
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
                f"Found {total} item{'s' if total != 1 else ''}:  "
                f"{n_fix} suggested fix{'es' if n_fix != 1 else ''},  "
                f"{n_rev} to review,  "
                f"{n_miss} missing.  "
                "Opening review window…"
            )
            self.after(300, self._open_review)

    def _analysis_error(self, msg):
        self._progress.stop()
        self._progress.pack_forget()
        self._analyze_btn.configure(state="normal")
        self._status.set("Error during analysis — see dialog for details.")
        messagebox.showerror(
            "Analysis Error",
            f"Something went wrong reading the file:\n\n{msg}\n\n"
            "Make sure the file is not open in Excel and try again.",
        )

    # ─────────────────────────────────────────────────────────────────────────
    def _open_review(self):
        ReviewWindow(self, self._issues, on_generate=self._generate)

    # ─────────────────────────────────────────────────────────────────────────
    def _generate(self):
        self._status.set("Generating new roster file…")
        self._progress.pack(anchor="w", padx=20, pady=(10, 0))
        self._progress.start(10)

        path   = self._filepath.get()
        rows   = list(self._rows)
        issues = self._issues

        def _run():
            try:
                out = write_output(path, self._headers, rows, issues)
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
        messagebox.showerror("Generation Error",
                             f"Could not write the output file:\n\n{msg}")
