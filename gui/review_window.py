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
    FIXED_BG, FIXED_FG,
    REJECTED_BG, REJECTED_FG,
    REVIEW_BG, REVIEW_FG,
    MISSING_BG, MISSING_FG,
    S_PRIMARY, S_OK, S_WARN,
)


def _make_scrollable(container: tk.Widget, bg: str = CARD_BG):
    """
    Build a Canvas + Scrollbar inside *container*.
    Returns (canvas, inner_frame).

    Scroll events are NOT bound here — the owning window handles them at the
    Toplevel level so that hovering over any child widget (Label, Checkbutton,
    etc.) still scrolls correctly.  See ReviewWindow._setup_scroll().
    """
    canvas = tk.Canvas(container, bg=bg, highlightthickness=0)
    sb     = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner  = tk.Frame(canvas, bg=bg)
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    # Keep scroll region and inner width in sync with content / canvas size
    inner.bind("<Configure>",
               lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",
                lambda e: canvas.itemconfig(win_id, width=e.width))

    return canvas, inner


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

        # Canvases for each tab — populated during _build_ui, used for scrolling
        self._tab_canvases: list[tk.Canvas | None] = [None, None, None]
        self._active_canvas: tk.Canvas | None = None

        self._build_ui()

    # ── Scroll setup ──────────────────────────────────────────────────────────

    def _setup_scroll(self, nb: ttk.Notebook) -> None:
        """
        Bind mouse-wheel events at the Toplevel level.

        Why here instead of per-widget?
          In Tk, events propagate from the widget under the cursor up through
          its parent chain to the Toplevel.  Binding at the Toplevel catches
          every scroll event on this window regardless of which child widget
          the mouse is over — no recursive per-widget binding needed.

        The active canvas is tracked via the Notebook tab-change event so we
        always scroll the visible list, not a hidden one.
        """
        def _on_tab_change(_e=None):
            idx = nb.index(nb.select()) if nb.tabs() else 0
            self._active_canvas = self._tab_canvases[idx]

        nb.bind("<<NotebookTabChanged>>", _on_tab_change)
        _on_tab_change()   # initialise to tab 0

        def _scroll(e):
            c = self._active_canvas
            if not c:
                return
            if sys.platform == "darwin":
                c.yview_scroll(int(-1 * e.delta), "units")
            else:
                c.yview_scroll(-1 * (e.delta // 120), "units")

        self.bind("<MouseWheel>", _scroll)
        self.bind("<Button-4>",
                  lambda e: self._active_canvas and self._active_canvas.yview_scroll(-1, "units"))
        self.bind("<Button-5>",
                  lambda e: self._active_canvas and self._active_canvas.yview_scroll(1, "units"))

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

        self._tab_canvases[0] = self._build_fixes_tab(t1)
        self._tab_canvases[1] = self._build_issues_tab(t2, self._review,  "orange")
        self._tab_canvases[2] = self._build_issues_tab(t3, self._missing, "red")

        # Wire up scroll AFTER canvases are created
        self._setup_scroll(nb)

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

        ttk.Button(
            bottom,
            text="Generate New Roster  ▶",
            style=S_PRIMARY,
            command=self._on_generate_clicked,
        ).pack(side="right")

    # ─────────────────────────────────────────────────────────────────────────
    def _build_fixes_tab(self, parent: tk.Frame) -> tk.Canvas | None:
        """Build the Suggested Fixes tab.  Returns the canvas (for scroll routing)."""
        if not self._auto_fixes:
            tk.Label(
                parent, text="No automatic fixes were found.",
                bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 11),
            ).pack(pady=40)
            return None

        # ── Accept All / Reject All toolbar ──────────────────────────────────
        toolbar = tk.Frame(parent, bg=APP_BG, pady=6)
        toolbar.pack(fill="x", padx=8)

        ttk.Button(toolbar, text="✓  Accept All",
                   style=S_OK, command=lambda: self._set_all(True)
                   ).pack(side="left", padx=(0, 6))

        ttk.Button(toolbar, text="✗  Reject All",
                   style=S_WARN, command=lambda: self._set_all(False)
                   ).pack(side="left")

        tk.Label(
            toolbar,
            text="Check = accept fix   ·   Uncheck = reject (highlighted in output file)",
            bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 8),
        ).pack(side="left", padx=14)

        # ── Scrollable list ───────────────────────────────────────────────────
        wrap = tk.Frame(parent, bg=APP_BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        canvas, inner = _make_scrollable(wrap)

        # Column header row
        hdr = tk.Frame(inner, bg="#D1DCE8")
        hdr.pack(fill="x")
        for text, w in [("", 3), ("Member", 24), ("Column", 18), ("Issue", 30), ("Change", 0)]:
            tk.Label(hdr, text=text, bg="#D1DCE8", fg=TEXT_MAIN,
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

            tk.Checkbutton(row_f, variable=var, command=_toggle,
                           bg=row_bg, activebackground=row_bg,
                           ).pack(side="left", padx=(8, 0))

            for text, w, wrap_w in [
                (iss.member_name,  24, 180),
                (iss.col_name,     18, 140),
                (iss.description,  30, 220),
                (iss.detail,        0, 280),
            ]:
                tk.Label(row_f, text=text, bg=row_bg, fg=TEXT_MAIN,
                         font=("Segoe UI", 9), width=w, anchor="w",
                         wraplength=wrap_w, justify="left",
                         ).pack(side="left", padx=5, pady=4)

        return canvas

    # ─────────────────────────────────────────────────────────────────────────
    def _build_issues_tab(self, parent: tk.Frame, issues: list[Issue],
                           kind: str) -> tk.Canvas | None:
        """Build a read-only issues tab.  Returns the canvas."""
        if not issues:
            tk.Label(
                parent, text=f"No {kind} issues found.",
                bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 11),
            ).pack(pady=40)
            return None

        tk.Label(
            parent,
            text="These items cannot be fixed automatically. "
                 "They will be highlighted in the output file with a comment explaining each one.",
            bg=APP_BG, fg=TEXT_MUTED, font=("Segoe UI", 9),
            wraplength=900, justify="left",
        ).pack(padx=8, pady=(6, 2), anchor="w")

        wrap = tk.Frame(parent, bg=APP_BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=4)
        canvas, inner = _make_scrollable(wrap)

        hdr = tk.Frame(inner, bg="#D1DCE8")
        hdr.pack(fill="x")
        for text, w in [("Member", 24), ("Column", 18), ("Issue", 32), ("Details", 0)]:
            tk.Label(hdr, text=text, bg="#D1DCE8", fg=TEXT_MAIN,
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
                tk.Label(row_f, text=text, bg=row_bg, fg=TEXT_MAIN,
                         font=("Segoe UI", 9), width=w, anchor="w",
                         wraplength=wrap_w, justify="left",
                         ).pack(side="left", padx=5, pady=4)

        return canvas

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
