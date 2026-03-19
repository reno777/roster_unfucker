"""
Centralized color palette and ttk style definitions.
Import constants and call apply_theme(root) once at startup.

Why ttk.Button instead of tk.Button?
  On macOS, tk.Button ignores custom bg/fg colors because the OS native
  renderer takes over.  ttk.Button + explicit style maps work on all platforms.
"""
import tkinter as tk
from tkinter import ttk

# ── Palette ───────────────────────────────────────────────────────────────────

# Header bar
HEADER_BG  = "#0F1F3D"   # Very dark navy
HEADER_FG  = "#FFFFFF"
HEADER_SUB = "#6B9FD4"   # Muted sky-blue subtitle

# Window / panel backgrounds
APP_BG     = "#F1F5F9"   # Light cool-gray
CARD_BG    = "#FFFFFF"
STRIPE     = "#F8FAFC"   # Barely-there alternate row tint
BORDER     = "#CBD5E1"   # Visible but not heavy border

# Text
TEXT_MAIN  = "#0F172A"   # Near-black
TEXT_MUTED = "#64748B"   # Medium slate
TEXT_LINK  = "#1D4ED8"   # Strong blue for file paths / links

# ── Button colors ─────────────────────────────────────────────────────────────
# These are used in ttk style maps so they actually render on macOS.

# Primary action (Analyze, Generate)
BTN_PRI_BG       = "#1D4ED8"   # Strong blue
BTN_PRI_BG_HOV   = "#1E40AF"   # Slightly darker on hover
BTN_PRI_BG_DIS   = "#93C5FD"   # Pale blue when disabled (still readable)
BTN_PRI_FG       = "#FFFFFF"
BTN_PRI_FG_DIS   = "#FFFFFF"   # Keep white — pale bg gives enough contrast

# Neutral / secondary (Browse, Close, Open Folder)
BTN_NEU_BG       = "#334155"   # Dark slate
BTN_NEU_BG_HOV   = "#1E293B"   # Darker on hover
BTN_NEU_FG       = "#FFFFFF"

# Accept (green)
BTN_OK_BG        = "#15803D"
BTN_OK_BG_HOV    = "#166534"
BTN_OK_FG        = "#FFFFFF"

# Reject / caution (amber)
BTN_WARN_BG      = "#B45309"
BTN_WARN_BG_HOV  = "#92400E"
BTN_WARN_FG      = "#FFFFFF"

# ── Highlight colors (UI badges + .xlsx cell fills) ───────────────────────────
FIXED_BG    = "#BBF7D0"   # Soft green   — accepted fix
FIXED_FG    = "#14532D"
REJECTED_BG = "#FEF08A"   # Soft yellow  — rejected fix
REJECTED_FG = "#713F12"
REVIEW_BG   = "#FED7AA"   # Soft orange  — needs review
REVIEW_FG   = "#7C2D12"
MISSING_BG  = "#FECACA"   # Soft red     — missing data
MISSING_FG  = "#7F1D1D"

# openpyxl fill colors (ARGB without #, alpha prefix FF for opaque)
XLSX_FIXED    = "FFBBF7D0"
XLSX_REJECTED = "FFFEF08A"
XLSX_REVIEW   = "FFFED7AA"
XLSX_MISSING  = "FFFECACA"
XLSX_HEADER   = "FF0F1F3D"


# ── ttk style names (use these as the `style=` argument) ─────────────────────
S_PRIMARY = "Primary.TButton"
S_NEUTRAL = "Neutral.TButton"
S_OK      = "OK.TButton"
S_WARN    = "Warn.TButton"


def apply_theme(root: tk.Misc) -> None:
    """
    Register all ttk styles.  Must be called once after the Tk root is created.
    Safe to call again on Toplevel windows — ttk shares styles within a process.
    """
    style = ttk.Style(root)

    try:
        style.theme_use("clam")   # Most customisable built-in theme
    except tk.TclError:
        pass

    # ── Notebook tabs ─────────────────────────────────────────────────────────
    style.configure("TNotebook",
                    background=APP_BG, borderwidth=0, tabmargins=[2, 4, 0, 0])
    style.configure("TNotebook.Tab",
                    background=APP_BG, foreground=TEXT_MUTED,
                    padding=[14, 7], font=("Segoe UI", 10))
    style.map("TNotebook.Tab",
              background=[("selected", CARD_BG), ("active", "#E2EAF4")],
              foreground=[("selected", TEXT_LINK)])

    # ── Scrollbar — thin, flat, modern ───────────────────────────────────────
    # arrowsize=0 removes the up/down arrows for a cleaner look.
    style.configure("Vertical.TScrollbar",
                    background="#94A3B8",   # thumb color
                    troughcolor="#E2E8F0",  # track color
                    borderwidth=0,
                    arrowsize=0,
                    relief="flat")
    style.map("Vertical.TScrollbar",
              background=[("active", "#64748B"), ("pressed", "#475569")])

    # ── Progressbar ───────────────────────────────────────────────────────────
    style.configure("TProgressbar",
                    troughcolor=BORDER, background=BTN_PRI_BG, borderwidth=0)

    # ── Button variants ───────────────────────────────────────────────────────
    # Base config shared by all button styles
    _base = dict(relief="flat", borderwidth=0, focusthickness=0,
                 font=("Segoe UI", 10, "bold"), padding=[16, 8])

    # Primary — main action buttons
    style.configure(S_PRIMARY, background=BTN_PRI_BG,
                    foreground=BTN_PRI_FG, **_base)
    style.map(S_PRIMARY,
              background=[("disabled", BTN_PRI_BG_DIS),
                          ("active",   BTN_PRI_BG_HOV)],
              foreground=[("disabled", BTN_PRI_FG_DIS)])

    # Neutral — secondary / utility buttons
    style.configure(S_NEUTRAL, background=BTN_NEU_BG,
                    foreground=BTN_NEU_FG, **_base)
    style.map(S_NEUTRAL,
              background=[("active", BTN_NEU_BG_HOV)],
              foreground=[])

    # OK / Accept
    style.configure(S_OK, background=BTN_OK_BG,
                    foreground=BTN_OK_FG, **_base)
    style.map(S_OK,
              background=[("active", BTN_OK_BG_HOV)],
              foreground=[])

    # Warn / Reject
    style.configure(S_WARN, background=BTN_WARN_BG,
                    foreground=BTN_WARN_FG, **_base)
    style.map(S_WARN,
              background=[("active", BTN_WARN_BG_HOV)],
              foreground=[])
