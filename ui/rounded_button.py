from __future__ import annotations

import tkinter as tk
from typing import Callable


class RoundedButton(tk.Canvas):

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        *,
        width: int = 180,
        height: int = 42,
        radius: int = 12,
        bg_color: str = "#4f46e5",
        hover_color: str = "#4338ca",
        disabled_color: str = "#edf2f0",
        border_color: str = "#4f46e5",
        hover_border_color: str | None = None,
        disabled_border_color: str | None = None,
        border_width: int = 1,
        text_color: str = "#ffffff",
        font: tuple[str, int, str] = ("Segoe UI", 10, "bold"),
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=self._resolve_parent_bg(parent),
        )
        self._text = text
        self._command = command
        self._radius = radius
        self._bg_color = bg_color
        self._hover_color = hover_color
        self._disabled_color = disabled_color
        self._border_color = border_color
        self._hover_border_color = hover_border_color or border_color
        self._disabled_border_color = disabled_border_color or disabled_color
        self._border_width = max(0, int(border_width))
        self._text_color = text_color
        self._font = font
        self._hovered = False
        self._state = tk.NORMAL

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Configure>", lambda _e: self._redraw())
        self._redraw()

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

    def set_state(self, state: str) -> None:
        self._state = state
        self._redraw()

    def set_text(self, text: str) -> None:
        self._text = text
        self._redraw()

    def set_palette(
        self,
        *,
        bg_color: str | None = None,
        hover_color: str | None = None,
        disabled_color: str | None = None,
        border_color: str | None = None,
        hover_border_color: str | None = None,
        disabled_border_color: str | None = None,
        text_color: str | None = None,
    ) -> None:
        if bg_color is not None:
            self._bg_color = bg_color
        if hover_color is not None:
            self._hover_color = hover_color
        if disabled_color is not None:
            self._disabled_color = disabled_color
        if border_color is not None:
            self._border_color = border_color
        if hover_border_color is not None:
            self._hover_border_color = hover_border_color
        if disabled_border_color is not None:
            self._disabled_border_color = disabled_border_color
        if text_color is not None:
            self._text_color = text_color
        self._redraw()

    def _on_enter(self, _event) -> None:
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event) -> None:
        self._hovered = False
        self._redraw()

    def _on_click(self, _event) -> None:
        if self._state != tk.DISABLED and self._command:
            self._command()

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
        self.create_polygon(
            points,
            fill=color,
            outline=color,
            smooth=True,
            splinesteps=36,
        )

    def _redraw(self) -> None:
        self.delete("all")
        w = int(self.winfo_width() or self.cget("width"))
        h = int(self.winfo_height() or self.cget("height"))

        if self._state == tk.DISABLED:
            fill = self._disabled_color
            border = self._disabled_border_color
            cursor = ""
        elif self._hovered:
            fill = self._hover_color
            border = self._hover_border_color
            cursor = "hand2"
        else:
            fill = self._bg_color
            border = self._border_color
            cursor = "hand2"

        self.configure(cursor=cursor)

        pad = 1.0
        self._draw_round_rect(pad, pad, w - pad, h - pad, self._radius, border)
        inner = pad + self._border_width
        self._draw_round_rect(
            inner,
            inner,
            w - inner,
            h - inner,
            max(0, self._radius - self._border_width),
            fill,
        )

        self.create_text(
            w // 2,
            h // 2,
            text=self._text,
            fill=self._text_color,
            font=self._font,
        )



