"""
Review window — shown after analysis, before generating the output file.

Layout:
  ┌─────────────────────────────────────────────────────┐
  │  Tab 1: Suggested Fixes      Tab 2: Issues to Review │
  │  [Accept All]  [Reject All]                          │
  │  ┌──────────────────────────────────────────────┐    │
  │  │ scrollable list of fixes with Accept/Reject  │    │
  │  └──────────────────────────────────────────────┘    │
  │                                                      │
  │              [Generate New Roster]                   │
  └─────────────────────────────────────────────────────┘
"""
import tkinter as tk
from tkinter import ttk, font as tkfont

from processor.issue import Issue, IssueType, Severity


# ── Colours (match writer.py) ─────────────────────────────────────────────────
CLR_FIX     = "#C6EFCE"   # green
CLR_REVIEW  = "#FFCC99"   # orange
CLR_MISSING = "#FFC7CE"   # red/pink
CLR_HDR     = "#1F497D"   # dark blue
CLR_WHITE   = "#FFFFFF"
CLR_STRIPE  = "#F5F5F5"


class ReviewWindow(tk.Toplevel):
    def __init__(self, parent, issues: list[Issue], on_generate):
        super().__init__(parent)
        self.title("Roster Review — Confirm Changes")
        self.geometry("900x650")
        self.resizable(True, True)
        self.configure(bg=CLR_WHITE)
        self.grab_set()  # modal

        self._issues     = issues
        self._on_generate = on_generate

        auto_fixes = [i for i in issues if i.issue_type == IssueType.AUTO_FIX]
        review     = [i for i in issues if i.issue_type == IssueType.NEEDS_REVIEW]
        missing    = [i for i in issues if i.issue_type == IssueType.MISSING_DATA]

        # Initialise all fix decisions to True (accepted) by default
        for iss in auto_fixes:
            iss.accepted = True

        self._fix_vars: dict[int, tk.BooleanVar] = {}  # id(issue) → BooleanVar

        self._build_ui(auto_fixes, review, missing)

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self, auto_fixes, review, missing):
        # ── Title bar ─────────────────────────────────────────────────────────
        title_frame = tk.Frame(self, bg=CLR_HDR, pady=10)
        title_frame.pack(fill="x")
        tk.Label(
            title_frame,
            text="Roster Review",
            bg=CLR_HDR, fg=CLR_WHITE,
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left", padx=16)

        summary = (
            f"{len(auto_fixes)} suggested fix{'es' if len(auto_fixes) != 1 else ''}  |  "
            f"{len(review)} issue{'s' if len(review) != 1 else ''} to review  |  "
            f"{len(missing)} missing data item{'s' if len(missing) != 1 else ''}"
        )
        tk.Label(
            title_frame, text=summary,
            bg=CLR_HDR, fg="#CCDDFF",
            font=("Segoe UI", 10),
        ).pack(side="right", padx=16)

        # ── Notebook tabs ─────────────────────────────────────────────────────
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=8)

        tab1 = tk.Frame(nb, bg=CLR_WHITE)
        tab2 = tk.Frame(nb, bg=CLR_WHITE)
        tab3 = tk.Frame(nb, bg=CLR_WHITE)

        nb.add(tab1, text=f"  Suggested Fixes ({len(auto_fixes)})  ")
        nb.add(tab2, text=f"  Issues to Review ({len(review)})  ")
        nb.add(tab3, text=f"  Missing Data ({len(missing)})  ")

        self._build_fixes_tab(tab1, auto_fixes)
        self._build_issues_tab(tab2, review,  CLR_REVIEW,  "orange")
        self._build_issues_tab(tab3, missing, CLR_MISSING, "red")

        # ── Bottom bar ────────────────────────────────────────────────────────
        bottom = tk.Frame(self, bg=CLR_WHITE, pady=10)
        bottom.pack(fill="x", padx=12)

        tk.Label(
            bottom,
            text="Accepted fixes will be applied automatically. "
                 "Rejected fixes will be highlighted yellow in the new file.",
            bg=CLR_WHITE, fg="#555555",
            font=("Segoe UI", 9),
            wraplength=650, justify="left",
        ).pack(side="left")

        gen_btn = tk.Button(
            bottom,
            text="Generate New Roster  ▶",
            command=self._on_generate_clicked,
            bg="#1F497D", fg=CLR_WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=20, pady=8,
            cursor="hand2",
        )
        gen_btn.pack(side="right")

    # ─────────────────────────────────────────────────────────────────────────
    def _build_fixes_tab(self, parent, fixes: list[Issue]):
        if not fixes:
            tk.Label(
                parent,
                text="No automatic fixes were found.",
                bg=CLR_WHITE, fg="#888888",
                font=("Segoe UI", 11),
            ).pack(pady=40)
            return

        # Accept All / Reject All buttons
        ctrl = tk.Frame(parent, bg=CLR_WHITE, pady=6)
        ctrl.pack(fill="x", padx=8)
        tk.Button(
            ctrl, text="Accept All",
            command=lambda: self._set_all(True),
            bg="#C6EFCE", fg="#0A5C0A",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            ctrl, text="Reject All",
            command=lambda: self._set_all(False),
            bg="#FFEB9C", fg="#7B5A00",
            font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4,
        ).pack(side="left")

        tk.Label(
            ctrl,
            text="Check = accept the fix.  Uncheck = keep original (will be highlighted in output).",
            bg=CLR_WHITE, fg="#555555",
            font=("Segoe UI", 8),
        ).pack(side="left", padx=12)

        # Scrollable list
        container = tk.Frame(parent, bg=CLR_WHITE)
        container.pack(fill="both", expand=True, padx=8, pady=(0, 4))

        canvas = tk.Canvas(container, bg=CLR_WHITE, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=CLR_WHITE)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(e):
            canvas.itemconfig(win_id, width=e.width)

        inner.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))

        # Column headers
        hdr = tk.Frame(inner, bg="#E8E8E8")
        hdr.pack(fill="x", pady=(0, 2))
        for text, w in [("Accept?", 7), ("Member", 22), ("Column", 18), ("Issue", 28), ("Change", 25)]:
            tk.Label(
                hdr, text=text, bg="#E8E8E8", fg="#333333",
                font=("Segoe UI", 9, "bold"),
                width=w, anchor="w",
            ).pack(side="left", padx=4, pady=3)

        for idx, iss in enumerate(fixes):
            bg = CLR_STRIPE if idx % 2 else CLR_WHITE
            row_frame = tk.Frame(inner, bg=bg, pady=3)
            row_frame.pack(fill="x")

            var = tk.BooleanVar(value=True)
            self._fix_vars[id(iss)] = var

            def _toggle(i=iss, v=var):
                i.accepted = v.get()

            chk = tk.Checkbutton(
                row_frame, variable=var, command=_toggle,
                bg=bg, activebackground=bg,
            )
            chk.pack(side="left", padx=(8, 0))

            for text, w in [
                (iss.member_name,  22),
                (iss.col_name,     18),
                (iss.description,  28),
                (iss.detail,       30),
            ]:
                tk.Label(
                    row_frame, text=text, bg=bg, fg="#222222",
                    font=("Segoe UI", 9),
                    width=w, anchor="w", wraplength=200,
                ).pack(side="left", padx=4)

    # ─────────────────────────────────────────────────────────────────────────
    def _build_issues_tab(self, parent, issues: list[Issue], row_colour: str, kind: str):
        if not issues:
            tk.Label(
                parent,
                text=f"No {kind} issues found.",
                bg=CLR_WHITE, fg="#888888",
                font=("Segoe UI", 11),
            ).pack(pady=40)
            return

        tk.Label(
            parent,
            text="These issues cannot be fixed automatically and will be highlighted in the output file.",
            bg=CLR_WHITE, fg="#555555",
            font=("Segoe UI", 9),
            wraplength=850, justify="left",
        ).pack(padx=8, pady=(6, 2), anchor="w")

        container = tk.Frame(parent, bg=CLR_WHITE)
        container.pack(fill="both", expand=True, padx=8, pady=4)

        canvas = tk.Canvas(container, bg=CLR_WHITE, highlightthickness=0)
        sb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=CLR_WHITE)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_configure(e):
            canvas.itemconfig(win_id, width=e.width)

        inner.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_configure)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))

        # Column headers
        hdr = tk.Frame(inner, bg="#E8E8E8")
        hdr.pack(fill="x", pady=(0, 2))
        for text, w in [("Member", 22), ("Column", 18), ("Issue", 30), ("Details", 40)]:
            tk.Label(
                hdr, text=text, bg="#E8E8E8", fg="#333333",
                font=("Segoe UI", 9, "bold"),
                width=w, anchor="w",
            ).pack(side="left", padx=4, pady=3)

        for idx, iss in enumerate(issues):
            bg = CLR_STRIPE if idx % 2 else CLR_WHITE
            row_frame = tk.Frame(inner, bg=bg, pady=3)
            row_frame.pack(fill="x")

            for text, w in [
                (iss.member_name,  22),
                (iss.col_name,     18),
                (iss.description,  30),
                (iss.detail,       40),
            ]:
                tk.Label(
                    row_frame, text=text, bg=bg, fg="#222222",
                    font=("Segoe UI", 9),
                    width=w, anchor="w", wraplength=300,
                ).pack(side="left", padx=4)

    # ─────────────────────────────────────────────────────────────────────────
    def _set_all(self, value: bool):
        for iss_id, var in self._fix_vars.items():
            var.set(value)
        for iss in self._issues:
            if iss.issue_type == IssueType.AUTO_FIX:
                iss.accepted = value

    def _on_generate_clicked(self):
        self.destroy()
        self._on_generate()
