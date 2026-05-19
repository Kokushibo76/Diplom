from __future__ import annotations

import tkinter as tk


class RoundedEntry(tk.Frame):

    def __init__(
        self,
        parent: tk.Widget,
        *,
        textvariable: tk.StringVar | None = None,
        width_chars: int = 30,
        show: str = "",
        height: int = 34,
        radius: int = 11,
    ) -> None:
        super().__init__(parent, bg=self._resolve_parent_bg(parent))
        self._height = height
        self._radius = radius
        self._bg = "#ffffff"
        self._border = "#e5e5e5"
        self._focus_border = "#000000"
        self._border_width = 1
        px_width = max(120, width_chars * 8 + 24)

        self._canvas = tk.Canvas(
            self,
            width=px_width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=self.cget("bg"),
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        self.entry = tk.Entry(
            self._canvas,
            textvariable=textvariable,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            bg="#ffffff",
            fg="#374151",
            font=("Segoe UI", 12),
            show=show,
            insertbackground="#000000",
            width=width_chars,
        )
        entry_height = max(20, height - 10)
        self._entry_window = self._canvas.create_window(12, height // 2, anchor="w", window=self.entry, height=entry_height)

        if textvariable:
            self.entry.delete(0, tk.END)
            self.entry.insert(0, textvariable.get())

        self._canvas.bind("<Configure>", self._on_canvas_resize)
        self.entry.bind("<FocusIn>", lambda _e: self._redraw(focused=True))
        self.entry.bind("<FocusOut>", lambda _e: self._redraw(focused=False))
        self._redraw(focused=False)

    @staticmethod
    def _resolve_parent_bg(parent: tk.Widget) -> str:
        for opt in ("bg", "background"):
            try:
                value = parent.cget(opt)
                if value:
                    return value
            except tk.TclError:
                continue
        return "#ffffff"

    def _on_canvas_resize(self, event) -> None:
        entry_height = max(20, self._height - 10)
        self._canvas.itemconfigure(self._entry_window, width=max(40, event.width - 24), height=entry_height)
        self._redraw(focused=self.entry.focus_get() is self.entry)

    def _draw_round_rect(self, x1: float, y1: float, x2: float, y2: float, r: float, color: str) -> None:
        if x2 <= x1 or y2 <= y1:
            return
        r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]
        self._canvas.create_polygon(
            points,
            fill=color,
            outline=color,
            smooth=True,
            splinesteps=30,
            tags="bg",
        )

    def _redraw(self, *, focused: bool) -> None:
        self._canvas.delete("bg")
        w = int(self._canvas.winfo_width() or self._canvas.cget("width"))
        h = int(self._height)
        border = self._focus_border if focused else self._border
        bw = self._border_width

        pad = 1.0
        self._draw_round_rect(pad, pad, w - pad, h - pad, self._radius, border)
        inner = pad + bw
        self._draw_round_rect(
            inner,
            inner,
            w - inner,
            h - inner,
            max(0, self._radius - bw),
            self._bg,
        )



