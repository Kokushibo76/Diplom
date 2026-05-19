from __future__ import annotations

import tkinter as tk
from tkinter import ttk



ACCENT_PRIMARY = "#4f46e5"
ACCENT_PRIMARY_DARK = "#4338ca"
SURFACE_BG = "#f5f3ff"
CARD_BG = "#ffffff"
TEXT_PRIMARY = "#1f2937"
TEXT_SECONDARY = "#6b7280"
BORDER_COLOR = "#e5e7eb"
DANGER_COLOR = "#dc2626"
DANGER_HOVER = "#b91c1c"


PAGE_PAD_X = 24
PAGE_PAD_Y = 20
SECTION_PAD_X = 16
SECTION_PAD_Y = 12
TABLE_PAD_BOTTOM = 16
CONTROL_GAP = 8


FONT_PAGE_TITLE = ("Segoe UI", 24, "bold")
FONT_SECTION_TITLE = ("Segoe UI", 10, "bold")
FONT_BUTTON = ("Segoe UI", 10, "bold")
FONT_TREE_BODY = ("Segoe UI", 10)
FONT_TREE_HEADER = ("Segoe UI", 10, "bold")


BUTTON_HEIGHT = 36
BUTTON_RADIUS = 10
TREE_ROW_HEIGHT = 30


def apply_treeview_style(style: ttk.Style) -> None:
    
    style.configure("Treeview", rowheight=TREE_ROW_HEIGHT, font=FONT_TREE_BODY)
    style.configure("Treeview.Heading", font=FONT_TREE_HEADER)


def set_expanding_grid(frame: tk.Widget, columns: int) -> None:
    
    for i in range(columns):
        frame.grid_columnconfigure(i, weight=1)
