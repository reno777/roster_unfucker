"""
Centralized color palette and ttk style setup for the application.
Import COLORS and call apply_theme(root) once at startup.
"""
import tkinter as tk
from tkinter import ttk

# ── Application color palette ─────────────────────────────────────────────────

# Header / brand bar
HEADER_BG   = "#1B2E4B"   # Deep navy blue
HEADER_FG   = "#FFFFFF"
HEADER_SUB  = "#7BA7CC"   # Muted light-blue subtitle text

# Window and panel backgrounds
APP_BG      = "#EEF2F7"   # Cool off-white — window background
CARD_BG     = "#FFFFFF"   # Pure white — card / panel interiors
STRIPE      = "#F4F7FB"   # Very subtle stripe for alternating list rows

# Text
TEXT_MAIN   = "#1E2D40"   # Near-black for primary labels
TEXT_MUTED  = "#6B7C93"   # Gray for helper / secondary text
TEXT_LINK   = "#2B6CB0"   # Blue for interactive / filename text

# Borders and dividers
BORDER      = "#C9D4E0"

# Buttons
BTN_PRIMARY = "#2563EB"   # Bright blue — main action
BTN_PRIMARY_FG = "#FFFFFF"
BTN_SUCCESS = "#16A34A"   # Green — accept
BTN_SUCCESS_FG = "#FFFFFF"
BTN_WARN    = "#CA8A04"   # Amber — reject
BTN_WARN_FG = "#FFFFFF"
BTN_NEUTRAL = "#64748B"   # Slate — cancel / close
BTN_NEUTRAL_FG = "#FFFFFF"

# ── Highlight colors (shared between UI and .xlsx output) ─────────────────────
# Used as tkinter bg AND as openpyxl fill hex (without #)

FIXED_BG    = "#BBFAD3"   # Soft green   — auto-fix accepted
FIXED_FG    = "#14532D"
REJECTED_BG = "#FEF9C3"   # Soft yellow  — fix rejected
REJECTED_FG = "#713F12"
REVIEW_BG   = "#FFEDD5"   # Soft orange  — needs review
REVIEW_FG   = "#7C2D12"
MISSING_BG  = "#FEE2E2"   # Soft red     — data absent
MISSING_FG  = "#7F1D1D"

# openpyxl versions (no #, 8-char with alpha prefix 00)
XLSX_FIXED    = "00BBFAD3"
XLSX_REJECTED = "00FEF9C3"
XLSX_REVIEW   = "00FFEDD5"
XLSX_MISSING  = "00FEE2E2"
XLSX_HEADER   = "001B2E4B"


def apply_theme(root: tk.Tk | tk.Toplevel) -> None:
    """Apply ttk style overrides for a cleaner look.  Call once after Tk() is created."""
    style = ttk.Style(root)

    # 'clam' is the most customisable built-in theme on all platforms
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass  # Fall back to whatever is available

    # Notebook (tabs)
    style.configure("TNotebook",
                    background=APP_BG,
                    borderwidth=0,
                    tabmargins=[2, 4, 0, 0])
    style.configure("TNotebook.Tab",
                    background=APP_BG,
                    foreground=TEXT_MUTED,
                    padding=[14, 6],
                    font=("Segoe UI", 10))
    style.map("TNotebook.Tab",
              background=[("selected", CARD_BG), ("active", "#D9E4F0")],
              foreground=[("selected", TEXT_LINK)])

    # Scrollbar — slim and unobtrusive
    style.configure("TScrollbar",
                    background=BORDER,
                    troughcolor=APP_BG,
                    borderwidth=0,
                    arrowsize=12)

    # Progressbar
    style.configure("TProgressbar",
                    troughcolor=APP_BG,
                    background=BTN_PRIMARY,
                    borderwidth=0)
