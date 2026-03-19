"""
Summary window — shown after the output file is generated.
Tells the user what was fixed, what still needs attention, and where the file is.
"""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import ttk


def _make_scrollable(container):
    canvas = tk.Canvas(container, bg="#FFFFFF", highlightthickness=0)
    sb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner = tk.Frame(canvas, bg="#FFFFFF")
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))

    def _scroll(e):
        if sys.platform == "darwin":
            canvas.yview_scroll(-1 * e.delta, "units")
        else:
            canvas.yview_scroll(-1 * (e.delta // 120), "units")

    canvas.bind("<Enter>", lambda e: (
        canvas.bind_all("<MouseWheel>", _scroll),
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units")),
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units")),
    ))
    canvas.bind("<Leave>", lambda e: (
        canvas.unbind_all("<MouseWheel>"),
        canvas.unbind_all("<Button-4>"),
        canvas.unbind_all("<Button-5>"),
    ))

    return canvas, inner

from processor.issue import Issue, IssueType


CLR_HDR     = "#1F497D"
CLR_WHITE   = "#FFFFFF"
CLR_FIX     = "#C6EFCE"
CLR_REJECTED = "#FFEB9C"
CLR_REVIEW  = "#FFCC99"
CLR_MISSING = "#FFC7CE"
CLR_STRIPE  = "#F5F5F5"


class SummaryWindow(tk.Toplevel):
    def __init__(self, parent, out_path: str, issues: list[Issue]):
        super().__init__(parent)
        self.title("Done — Roster Generated")
        self.geometry("820x540")
        self.resizable(True, True)
        self.configure(bg=CLR_WHITE)
        self.grab_set()

        self._out_path = out_path
        self._build_ui(issues)

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self, issues):
        accepted  = [i for i in issues if i.issue_type == IssueType.AUTO_FIX and i.accepted is True]
        rejected  = [i for i in issues if i.issue_type == IssueType.AUTO_FIX and i.accepted is False]
        review    = [i for i in issues if i.issue_type == IssueType.NEEDS_REVIEW]
        missing   = [i for i in issues if i.issue_type == IssueType.MISSING_DATA]
        still_act = rejected + review + missing

        # ── Header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=CLR_HDR, pady=12)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="Roster Generated Successfully",
            bg=CLR_HDR, fg=CLR_WHITE,
            font=("Segoe UI", 15, "bold"),
        ).pack(side="left", padx=16)

        # ── File path bar ─────────────────────────────────────────────────────
        path_frame = tk.Frame(self, bg="#F0F0F0", pady=8)
        path_frame.pack(fill="x", padx=12, pady=(8, 0))

        tk.Label(
            path_frame, text="New file saved to:",
            bg="#F0F0F0", fg="#333333",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(8, 4))

        tk.Label(
            path_frame, text=self._out_path,
            bg="#F0F0F0", fg="#1F497D",
            font=("Segoe UI", 9),
        ).pack(side="left")

        tk.Button(
            path_frame, text="Open File",
            command=self._open_file,
            bg=CLR_HDR, fg=CLR_WHITE,
            font=("Segoe UI", 9, "bold"),
            relief="flat", padx=10, pady=3,
            cursor="hand2",
        ).pack(side="right", padx=8)

        tk.Button(
            path_frame, text="Open Folder",
            command=self._open_folder,
            bg="#666666", fg=CLR_WHITE,
            font=("Segoe UI", 9),
            relief="flat", padx=10, pady=3,
            cursor="hand2",
        ).pack(side="right", padx=(0, 4))

        # ── Stats strip ───────────────────────────────────────────────────────
        stats = tk.Frame(self, bg=CLR_WHITE, pady=8)
        stats.pack(fill="x", padx=12)

        for label, count, bg, fg in [
            (f"{len(accepted)} fix{'es' if len(accepted)!=1 else ''} applied",
             None, CLR_FIX,     "#0A5C0A"),
            (f"{len(rejected)} fix{'es' if len(rejected)!=1 else ''} rejected",
             None, CLR_REJECTED, "#7B5A00"),
            (f"{len(review)} item{'s' if len(review)!=1 else ''} need review",
             None, CLR_REVIEW,  "#7B3A00"),
            (f"{len(missing)} missing data item{'s' if len(missing)!=1 else ''}",
             None, CLR_MISSING, "#7B0000"),
        ]:
            tk.Label(
                stats, text=f"  {label}  ",
                bg=bg, fg=fg,
                font=("Segoe UI", 10, "bold"),
                relief="flat", padx=8, pady=5,
            ).pack(side="left", padx=(0, 6))

        # ── Still-needs-attention list ────────────────────────────────────────
        if still_act:
            tk.Label(
                self,
                text="The following items still need your attention in the new file:",
                bg=CLR_WHITE, fg="#333333",
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=12, pady=(8, 2))

            container = tk.Frame(self, bg=CLR_WHITE)
            container.pack(fill="both", expand=True, padx=12, pady=(0, 8))
            canvas, inner = _make_scrollable(container)

            hdr2 = tk.Frame(inner, bg="#E8E8E8")
            hdr2.pack(fill="x")
            for text, w in [("Type", 12), ("Member", 22), ("Column", 16), ("What to do", 45)]:
                tk.Label(hdr2, text=text, bg="#E8E8E8", fg="#333333",
                         font=("Segoe UI", 9, "bold"), width=w, anchor="w"
                         ).pack(side="left", padx=4, pady=3)

            for idx, iss in enumerate(still_act):
                if iss.issue_type == IssueType.AUTO_FIX:
                    tag, bg = "Rejected Fix", CLR_REJECTED
                elif iss.issue_type == IssueType.NEEDS_REVIEW:
                    tag, bg = "Needs Review", CLR_REVIEW
                else:
                    tag, bg = "Missing Data", CLR_MISSING

                if idx % 2:
                    bg = CLR_STRIPE

                row_f = tk.Frame(inner, bg=bg, pady=2)
                row_f.pack(fill="x")

                for text, w in [
                    (tag,             12),
                    (iss.member_name, 22),
                    (iss.col_name,    16),
                    (iss.detail,      45),
                ]:
                    tk.Label(row_f, text=text, bg=bg, fg="#222222",
                             font=("Segoe UI", 9), width=w, anchor="w",
                             wraplength=350
                             ).pack(side="left", padx=4)
        else:
            tk.Label(
                self,
                text="Everything looks great — no outstanding issues!",
                bg=CLR_WHITE, fg="#0A5C0A",
                font=("Segoe UI", 12, "bold"),
            ).pack(pady=30)

        # ── Close button ──────────────────────────────────────────────────────
        tk.Button(
            self, text="Close",
            command=self.destroy,
            bg="#888888", fg=CLR_WHITE,
            font=("Segoe UI", 10), relief="flat", padx=16, pady=6,
        ).pack(pady=(0, 12))

    # ─────────────────────────────────────────────────────────────────────────
    def _open_file(self):
        path = self._out_path
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _open_folder(self):
        folder = os.path.dirname(self._out_path)
        if sys.platform == "win32":
            subprocess.Popen(["explorer", folder])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
