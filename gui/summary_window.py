"""
Summary window — shown after the output file has been generated.

Displays:
  - Path to the new file + Open File / Open Folder buttons
  - Count badges: fixed / rejected / needs-review / missing
  - Scrollable list of everything that still needs attention
"""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import ttk

from processor.issue import Issue, IssueType
from .theme import (
    apply_theme,
    APP_BG, CARD_BG, STRIPE, BORDER,
    HEADER_BG, HEADER_FG,
    TEXT_MAIN, TEXT_MUTED, TEXT_LINK,
    FIXED_BG, FIXED_FG,
    REJECTED_BG, REJECTED_FG,
    REVIEW_BG, REVIEW_FG,
    MISSING_BG, MISSING_FG,
    S_PRIMARY, S_NEUTRAL,
)


def _make_scrollable(container: tk.Widget, bg: str = CARD_BG):
    """
    Build a Canvas + Scrollbar inside *container*.
    Returns (canvas, inner_frame).
    Scroll events are bound at the Toplevel level — see SummaryWindow._setup_scroll().
    """
    canvas = tk.Canvas(container, bg=bg, highlightthickness=0)
    sb     = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner  = tk.Frame(canvas, bg=bg)
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    inner.bind("<Configure>",
               lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>",
                lambda e: canvas.itemconfig(win_id, width=e.width))

    return canvas, inner


class SummaryWindow(tk.Toplevel):
    def __init__(self, parent, out_path: str, issues: list[Issue]):
        super().__init__(parent)
        self.title("Roster Unfucker 9000 — Done")
        self.geometry("860x560")
        self.resizable(True, True)
        self.configure(bg=APP_BG)
        self.grab_set()

        apply_theme(self)

        self._out_path = out_path
        self._build_ui(issues)

    # ── Scroll setup ──────────────────────────────────────────────────────────

    def _setup_scroll(self, canvas: tk.Canvas) -> None:
        """
        Route all mouse-wheel events on this window to *canvas*.
        Binding at the Toplevel level catches events from every child widget
        via natural event propagation (child → parent → Toplevel).
        """
        def _scroll(e):
            if sys.platform == "darwin":
                canvas.yview_scroll(int(-1 * e.delta), "units")
            else:
                canvas.yview_scroll(-1 * (e.delta // 120), "units")

        self.bind("<MouseWheel>", _scroll)
        self.bind("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        self.bind("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self, issues: list[Issue]):
        accepted  = [i for i in issues if i.issue_type == IssueType.AUTO_FIX and i.accepted is True]
        rejected  = [i for i in issues if i.issue_type == IssueType.AUTO_FIX and i.accepted is False]
        review    = [i for i in issues if i.issue_type == IssueType.NEEDS_REVIEW]
        missing   = [i for i in issues if i.issue_type == IssueType.MISSING_DATA]
        still_act = rejected + review + missing

        # ── Header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=HEADER_BG, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Roster Generated Successfully",
                 bg=HEADER_BG, fg="#FFFFFF",
                 font=("Segoe UI", 15, "bold"),
                 ).pack(side="left", padx=16)

        # ── File path bar ─────────────────────────────────────────────────────
        path_card = tk.Frame(self, bg=CARD_BG,
                             highlightthickness=1, highlightbackground=BORDER)
        path_card.pack(fill="x", padx=14, pady=(12, 0))

        inner_path = tk.Frame(path_card, bg=CARD_BG)
        inner_path.pack(fill="x", padx=12, pady=8)

        # IMPORTANT: pack right-side buttons BEFORE the expanding left-side label.
        # If the label is packed first, it claims all horizontal space and the
        # buttons end up off-screen / invisible.
        ttk.Button(inner_path, text="Open File",
                   style=S_PRIMARY, command=self._open_file,
                   ).pack(side="right")
        ttk.Button(inner_path, text="Open Folder",
                   style=S_NEUTRAL, command=self._open_folder,
                   ).pack(side="right", padx=(0, 6))

        tk.Label(inner_path, text="Saved to:",
                 bg=CARD_BG, fg=TEXT_MUTED,
                 font=("Segoe UI", 9, "bold"),
                 ).pack(side="left")
        tk.Label(inner_path, text=self._out_path,
                 bg=CARD_BG, fg=TEXT_LINK,
                 font=("Segoe UI", 9),
                 ).pack(side="left", padx=(6, 0))

        # ── Stats badges ──────────────────────────────────────────────────────
        badges = tk.Frame(self, bg=APP_BG)
        badges.pack(fill="x", padx=14, pady=10)

        def _badge(text, bg, fg):
            tk.Label(badges, text=f"  {text}  ",
                     bg=bg, fg=fg,
                     font=("Segoe UI", 10, "bold"),
                     relief="flat", padx=6, pady=6,
                     ).pack(side="left", padx=(0, 8))

        _badge(f"{len(accepted)} fix{'es' if len(accepted)!=1 else ''} applied",
               FIXED_BG, FIXED_FG)
        _badge(f"{len(rejected)} fix{'es' if len(rejected)!=1 else ''} rejected",
               REJECTED_BG, REJECTED_FG)
        _badge(f"{len(review)} item{'s' if len(review)!=1 else ''} need review",
               REVIEW_BG, REVIEW_FG)
        _badge(f"{len(missing)} missing data item{'s' if len(missing)!=1 else ''}",
               MISSING_BG, MISSING_FG)

        # ── Still-needs-attention list (or all-clear message) ─────────────────
        if still_act:
            tk.Label(
                self,
                text="The following items still need your attention "
                     "(highlighted in the new file with explanatory comments):",
                bg=APP_BG, fg=TEXT_MAIN,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=14, pady=(0, 4))

            wrap = tk.Frame(self, bg=APP_BG)
            wrap.pack(fill="both", expand=True, padx=14, pady=(0, 8))
            canvas, inner = _make_scrollable(wrap)

            hdr2 = tk.Frame(inner, bg="#D1DCE8")
            hdr2.pack(fill="x")
            for text, w in [("Type", 14), ("Member", 24), ("Column", 16), ("Detail", 0)]:
                tk.Label(hdr2, text=text, bg="#D1DCE8", fg=TEXT_MAIN,
                         font=("Segoe UI", 9, "bold"), width=w, anchor="w",
                         ).pack(side="left", padx=6, pady=4)

            for idx, iss in enumerate(still_act):
                if iss.issue_type == IssueType.AUTO_FIX:
                    tag, badge_bg, badge_fg = "Rejected Fix", REJECTED_BG, REJECTED_FG
                elif iss.issue_type == IssueType.NEEDS_REVIEW:
                    tag, badge_bg, badge_fg = "Needs Review", REVIEW_BG, REVIEW_FG
                else:
                    tag, badge_bg, badge_fg = "Missing Data", MISSING_BG, MISSING_FG

                row_bg = STRIPE if idx % 2 else CARD_BG
                row_f  = tk.Frame(inner, bg=row_bg)
                row_f.pack(fill="x")

                tk.Label(row_f, text=f" {tag} ",
                         bg=badge_bg, fg=badge_fg,
                         font=("Segoe UI", 8, "bold"),
                         ).pack(side="left", padx=(6, 2), pady=4)

                for text, w, wrap_w in [
                    (iss.member_name, 24, 180),
                    (iss.col_name,    16, 120),
                    (iss.detail,       0, 380),
                ]:
                    tk.Label(row_f, text=text, bg=row_bg, fg=TEXT_MAIN,
                             font=("Segoe UI", 9), width=w, anchor="w",
                             wraplength=wrap_w, justify="left",
                             ).pack(side="left", padx=5, pady=4)

            # Wire up scroll to this window's single canvas
            self._setup_scroll(canvas)

        else:
            tk.Label(
                self,
                text="✓  Everything looks great — no outstanding issues!",
                bg=APP_BG, fg=FIXED_FG,
                font=("Segoe UI", 12, "bold"),
            ).pack(pady=30)

        # ── Close ─────────────────────────────────────────────────────────────
        ttk.Button(self, text="Close",
                   style=S_NEUTRAL, command=self.destroy,
                   ).pack(pady=(0, 12))

    # ─────────────────────────────────────────────────────────────────────────
    def _open_file(self):
        if sys.platform == "win32":
            os.startfile(self._out_path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", self._out_path])
        else:
            subprocess.Popen(["xdg-open", self._out_path])

    def _open_folder(self):
        folder = os.path.dirname(self._out_path)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", folder])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
