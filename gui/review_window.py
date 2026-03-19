"""
Review window — shown after analysis, before the output file is generated.

Tabs:
  1. Suggested Fixes  — auto-fixable issues; each has an Accept / Reject checkbox
  2. Issues to Review — non-fixable issues that need human attention
  3. Missing Data     — fields that are simply absent

The user clicks "Generate New Roster" when done reviewing.
Accepted fixes are applied; rejected ones are highlighted in the output file.
"""
import sys
import tkinter as tk
from tkinter import ttk

from processor.issue import Issue, IssueType
from .theme import (
    apply_theme,
    APP_BG, CARD_BG, STRIPE, BORDER,
    HEADER_BG, HEADER_FG, HEADER_SUB,
    TEXT_MAIN, TEXT_MUTED,
    BTN_PRIMARY, BTN_PRIMARY_FG,
    BTN_SUCCESS, BTN_SUCCESS_FG,
    BTN_WARN, BTN_WARN_FG,
    FIXED_BG, FIXED_FG,
    REJECTED_BG, REJECTED_FG,
    REVIEW_BG, REVIEW_FG,
    MISSING_BG, MISSING_FG,
)


# ── Scroll helper ─────────────────────────────────────────────────────────────

def _make_scrollable(container: tk.Widget, bg: str = CARD_BG):
    """
    Build a Canvas + Scrollbar inside *container*.
    Returns (canvas, inner_frame, finalize_fn).

    Call finalize_fn() AFTER populating inner_frame.  It recursively binds
    MouseWheel / Button-4/5 events to every widget in the frame so scrolling
    works regardless of which child widget the cursor is over.

    Scroll behaviour is platform-aware:
      macOS   — event.delta is ±1..10; use directly
      Windows — event.delta is ±120; divide by 120
      Linux   — Button-4 / Button-5 events
    """
    canvas = tk.Canvas(container, bg=bg, highlightthickness=0)
    sb     = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner  = tk.Frame(canvas, bg=bg)
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    # Resize scroll region when content changes
    inner.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
    )
    # Keep inner frame width in sync with canvas width
    canvas.bind(
        "<Configure>",
        lambda e: canvas.itemconfig(win_id, width=e.width),
    )

    # ── Scroll event handlers ─────────────────────────────────────────────────
    def _on_scroll(e):
        if sys.platform == "darwin":
            canvas.yview_scroll(int(-1 * e.delta), "units")
        else:
            canvas.yview_scroll(-1 * (e.delta // 120), "units")

    def _on_down(e): canvas.yview_scroll(1, "units")
    def _on_up(e):   canvas.yview_scroll(-1, "units")

    def _bind_tree(widget: tk.Widget):
        """Recursively attach scroll handlers to widget and all its children."""
        widget.bind("<MouseWheel>", _on_scroll, add="+")
        widget.bind("<Button-4>",   _on_up,     add="+")
        widget.bind("<Button-5>",   _on_down,   add="+")
        for child in widget.winfo_children():
            _bind_tree(child)

    def finalize():
        """Bind scroll to canvas + every widget inside inner_frame."""
        _bind_tree(canvas)
        _bind_tree(inner)

    return canvas, inner, finalize


# ── Review window ─────────────────────────────────────────────────────────────

class ReviewWindow(tk.Toplevel):
    def __init__(self, parent, issues: list[Issue], on_generate):
        super().__init__(parent)
        self.title("Roster Unfucker 9000 — Review Changes")
        self.geometry("960x680")
        self.resizable(True, True)
        self.configure(bg=APP_BG)
        self.grab_set()   # block the main window while this is open

        apply_theme(self)

        self._issues      = issues
        self._on_generate = on_generate

        # Partition issues by type
        self._auto_fixes = [i for i in issues if i.issue_type == IssueType.AUTO_FIX]
        self._review     = [i for i in issues if i.issue_type == IssueType.NEEDS_REVIEW]
        self._missing    = [i for i in issues if i.issue_type == IssueType.MISSING_DATA]

        # All suggested fixes start as accepted; user unchecks to reject
        for iss in self._auto_fixes:
            iss.accepted = True

        # BooleanVar per fix so checkboxes can be toggled
        self._fix_vars: dict[int, tk.BooleanVar] = {}

        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── Top bar ───────────────────────────────────────────────────────────
        bar = tk.Frame(self, bg=HEADER_BG, pady=12)
        bar.pack(fill="x")

        tk.Label(
            bar, text="Review Changes",
            bg=HEADER_BG, fg=HEADER_FG,
            font=("Segoe UI", 15, "bold"),
        ).pack(side="left", padx=16)

        summary = (
            f"{len(self._auto_fixes)} suggested  ·  "
            f"{len(self._review)} to review  ·  "
            f"{len(self._missing)} missing"
        )
        tk.Label(
            bar, text=summary,
            bg=HEADER_BG, fg=HEADER_SUB,
            font=("Segoe UI", 9),
        ).pack(side="right", padx=16)

        # ── Notebook ──────────────────────────────────────────────────────────
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=14, pady=10)

        t1 = tk.Frame(nb, bg=APP_BG)
        t2 = tk.Frame(nb, bg=APP_BG)
        t3 = tk.Frame(nb, bg=APP_BG)

        nb.add(t1, text=f"  Suggested Fixes ({len(self._auto_fixes)})  ")
        nb.add(t2, text=f"  Issues to Review ({len(self._review)})  ")
        nb.add(t3, text=f"  Missing Data ({len(self._missing)})  ")

        self._build_fixes_tab(t1)
        self._build_issues_tab(t2, self._review,  REVIEW_BG,  "orange")
        self._build_issues_tab(t3, self._missing, MISSING_BG, "red")

        # ── Bottom action bar ─────────────────────────────────────────────────
        bottom = tk.Frame(self, bg=APP_BG, pady=10)
        bottom.pack(fill="x", padx=14)

        tk.Label(
            bottom,
            text="Checked = fix will be applied.  "
                 "Unchecked = original kept, cell highlighted yellow in output.",
            bg=APP_BG, fg=TEXT_MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left")

        tk.Button(
            bottom,
            text="Generate New Roster  ▶",
            command=self._on_generate_clicked,
            bg=BTN_PRIMARY, fg=BTN_PRIMARY_FG,
            font=("Segoe UI", 11, "bold"),
            relief="flat", bd=0, padx=22, pady=9,
            cursor="hand2",
            activebackground="#1D4ED8",
            activeforeground=BTN_PRIMARY_FG,
        ).pack(side="right")

    # ─────────────────────────────────────────────────────────────────────────
    def _build_fixes_tab(self, parent: tk.Frame):
        if not self._auto_fixes:
            tk.Label(
                parent, text="No automatic fixes were found.",
                bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 11),
            ).pack(pady=40)
            return

        # ── Accept All / Reject All toolbar ──────────────────────────────────
        toolbar = tk.Frame(parent, bg=APP_BG, pady=6)
        toolbar.pack(fill="x", padx=8)

        tk.Button(
            toolbar, text="✓  Accept All",
            command=lambda: self._set_all(True),
            bg=FIXED_BG, fg=FIXED_FG,
            font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4,
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            toolbar, text="✗  Reject All",
            command=lambda: self._set_all(False),
            bg=REJECTED_BG, fg=REJECTED_FG,
            font=("Segoe UI", 9, "bold"), relief="flat", padx=12, pady=4,
        ).pack(side="left")

        tk.Label(
            toolbar,
            text="Check = accept   ·   Uncheck = reject (highlighted in output file)",
            bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 8),
        ).pack(side="left", padx=14)

        # ── Scrollable list ───────────────────────────────────────────────────
        wrap = tk.Frame(parent, bg=APP_BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=(0, 4))

        canvas, inner, finalize = _make_scrollable(wrap, bg=CARD_BG)

        # Column header row
        hdr = tk.Frame(inner, bg=BORDER)
        hdr.pack(fill="x")
        for text, w in [("", 3), ("Member", 24), ("Column", 18), ("Issue", 30), ("Change", 0)]:
            tk.Label(
                hdr, text=text, bg="#D1DCE8", fg=TEXT_MAIN,
                font=("Segoe UI", 9, "bold"), width=w, anchor="w",
            ).pack(side="left", padx=6, pady=4)

        # One row per fix
        for idx, iss in enumerate(self._auto_fixes):
            row_bg = STRIPE if idx % 2 else CARD_BG
            row_f  = tk.Frame(inner, bg=row_bg)
            row_f.pack(fill="x")

            var = tk.BooleanVar(value=True)
            self._fix_vars[id(iss)] = var

            def _toggle(i=iss, v=var):
                i.accepted = v.get()

            tk.Checkbutton(
                row_f, variable=var, command=_toggle,
                bg=row_bg, activebackground=row_bg,
            ).pack(side="left", padx=(8, 0))

            for text, w, wrap_w in [
                (iss.member_name,  24, 180),
                (iss.col_name,     18, 140),
                (iss.description,  30, 220),
                (iss.detail,        0, 280),
            ]:
                tk.Label(
                    row_f, text=text, bg=row_bg, fg=TEXT_MAIN,
                    font=("Segoe UI", 9), width=w, anchor="w",
                    wraplength=wrap_w, justify="left",
                ).pack(side="left", padx=5, pady=4)

        # Bind mouse wheel to every widget AFTER all rows are built
        finalize()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_issues_tab(self, parent: tk.Frame, issues: list[Issue],
                           row_colour: str, kind: str):
        if not issues:
            tk.Label(
                parent, text=f"No {kind} issues found.",
                bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 11),
            ).pack(pady=40)
            return

        tk.Label(
            parent,
            text="These items cannot be fixed automatically. "
                 "They will be highlighted in the output file with a comment explaining each one.",
            bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 9),
            wraplength=900, justify="left",
        ).pack(padx=8, pady=(6, 2), anchor="w")

        wrap = tk.Frame(parent, bg=APP_BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=4)

        canvas, inner, finalize = _make_scrollable(wrap, bg=CARD_BG)

        # Column header row
        hdr = tk.Frame(inner, bg="#D1DCE8")
        hdr.pack(fill="x")
        for text, w in [("Member", 24), ("Column", 18), ("Issue", 32), ("Details", 0)]:
            tk.Label(
                hdr, text=text, bg="#D1DCE8", fg=TEXT_MAIN,
                font=("Segoe UI", 9, "bold"), width=w, anchor="w",
            ).pack(side="left", padx=6, pady=4)

        for idx, iss in enumerate(issues):
            row_bg = STRIPE if idx % 2 else CARD_BG
            row_f  = tk.Frame(inner, bg=row_bg)
            row_f.pack(fill="x")

            for text, w, wrap_w in [
                (iss.member_name,  24, 180),
                (iss.col_name,     18, 140),
                (iss.description,  32, 240),
                (iss.detail,        0, 340),
            ]:
                tk.Label(
                    row_f, text=text, bg=row_bg, fg=TEXT_MAIN,
                    font=("Segoe UI", 9), width=w, anchor="w",
                    wraplength=wrap_w, justify="left",
                ).pack(side="left", padx=5, pady=4)

        finalize()

    # ─────────────────────────────────────────────────────────────────────────
    def _set_all(self, value: bool):
        """Accept or reject every fix at once."""
        for var in self._fix_vars.values():
            var.set(value)
        for iss in self._auto_fixes:
            iss.accepted = value

    def _on_generate_clicked(self):
        self.destroy()
        self._on_generate()
