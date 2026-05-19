from __future__ import annotations

import tkinter as tk
from typing import Any, Callable, Optional

import customtkinter as ctk


class ModernTable(ctk.CTkScrollableFrame):
    
    def __init__(
        self,
        parent: Any,
        columns: list[dict],
        header_color: str = "#f0f2f5",
        odd_row_color: str = "#ffffff",
        even_row_color: str = "#f9fafb",
        header_text_color: str = "#1e1b4b",
        row_text_color: str = "#374151",
        selected_color: str = "#e0e7ff",
        row_height: int = 40,
        on_select: Optional[Callable[[int, dict], None]] = None,
        on_double_click: Optional[Callable[[int, dict], None]] = None,
        **kwargs,
    ) -> None:

        kwargs.setdefault("fg_color", "transparent")
        kwargs.setdefault("corner_radius", 0)
        kwargs.setdefault("scrollbar_button_color", "gray40")
        kwargs.setdefault("scrollbar_button_hover_color", "gray50")

        super().__init__(parent, **kwargs)

        self.columns = columns
        self.header_color = header_color
        self.odd_row_color = odd_row_color
        self.even_row_color = even_row_color
        self.header_text_color = header_text_color
        self.row_text_color = row_text_color
        self.selected_color = selected_color
        self.row_height = row_height
        self.on_select = on_select
        self.on_double_click = on_double_click

        self._data: list[dict] = []
        self._row_frames: list[ctk.CTkFrame] = []
        self._selected_index: Optional[int] = None
        self._selected_frame: Optional[ctk.CTkFrame] = None


        self.columnconfigure(0, weight=1)


        self._build_header()

    def _build_header(self) -> None:
        
        self.header_frame = ctk.CTkFrame(
            self,
            fg_color=self.header_color,
            corner_radius=0,
            height=self.row_height,
        )
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        self.header_frame.grid_propagate(False)


        for i, col in enumerate(self.columns):
            weight = col.get("weight", 1)
            width = col.get("width", 80)
            self.header_frame.columnconfigure(i, weight=weight, minsize=width, uniform="col")


        for i, col in enumerate(self.columns):
            label = ctk.CTkLabel(
                self.header_frame,
                text=col.get("header", col.get("key", "")),
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=self.header_text_color,
                fg_color="transparent",
                anchor=col.get("anchor", "w"),
            )
            label.grid(
                row=0,
                column=i,
                sticky="nsew",
                padx=10,
                pady=5,
            )

    def clear(self) -> None:
        
        for frame in self._row_frames:
            frame.destroy()
        self._row_frames.clear()
        self._data.clear()
        self._selected_index = None
        self._selected_frame = None

    def set_data(self, data: list[dict]) -> None:
        
        self.clear()
        self._data = data
        self._build_rows()

    def _build_rows(self) -> None:
        
        for row_idx, row_data in enumerate(self._data):
            self._create_row(row_idx, row_data)

    def _create_row(self, row_idx: int, row_data: dict) -> ctk.CTkFrame:
        

        if self._selected_index == row_idx:
            bg_color = self.selected_color
        else:
            bg_color = self.odd_row_color if (row_idx % 2 == 0) else self.even_row_color

        row_frame = ctk.CTkFrame(
            self,
            fg_color=bg_color,
            corner_radius=0,
            height=self.row_height,
        )

        row_frame.grid(row=row_idx + 1, column=0, sticky="ew", padx=0, pady=0)
        row_frame.grid_propagate(False)


        for i, col in enumerate(self.columns):
            weight = col.get("weight", 1)
            width = col.get("width", 80)
            row_frame.columnconfigure(i, weight=weight, minsize=width, uniform="col")


        for i, col in enumerate(self.columns):
            key = col.get("key", "")
            value = row_data.get(key, "")
            if value is None:
                value = ""

            text = str(value)

            max_len = col.get("max_length", 50)
            if len(text) > max_len:
                text = text[:max_len - 3] + "..."


            cell_frame = ctk.CTkFrame(
                row_frame,
                fg_color="transparent",
                corner_radius=0,
                width=col.get("width", 80) - 20,
                height=self.row_height - 10,
            )
            cell_frame.grid(
                row=0,
                column=i,
                sticky="nsew",
                padx=10,
                pady=5,
            )
            cell_frame.grid_propagate(False)

            label = ctk.CTkLabel(
                cell_frame,
                text=text,
                font=ctk.CTkFont(size=11),
                text_color=self.row_text_color,
                fg_color="transparent",
                anchor=col.get("anchor", "w"),
            )
            label.place(x=0, y=0, anchor="nw")


            cell_frame.bind("<Button-1>", lambda e, idx=row_idx: self._on_row_click(idx))
            label.bind("<Button-1>", lambda e, idx=row_idx: self._on_row_click(idx))
            if self.on_double_click:
                cell_frame.bind("<Double-Button-1>", lambda e, idx=row_idx: self._on_row_double_click(idx))
                label.bind("<Double-Button-1>", lambda e, idx=row_idx: self._on_row_double_click(idx))


        if self.on_double_click:
            row_frame.bind("<Double-Button-1>", lambda e, idx=row_idx: self._on_row_double_click(idx))

        self._row_frames.append(row_frame)
        return row_frame

    def _on_row_click(self, row_idx: int) -> None:
        

        if self._selected_frame and self._selected_index is not None:
            prev_bg = self.odd_row_color if (self._selected_index % 2 == 0) else self.even_row_color
            self._selected_frame.configure(fg_color=prev_bg)


        self._selected_index = row_idx
        self._selected_frame = self._row_frames[row_idx]
        self._selected_frame.configure(fg_color=self.selected_color)

        if self.on_select:
            self.on_select(row_idx, self._data[row_idx])

    def _on_row_double_click(self, row_idx: int) -> None:
        
        if self.on_double_click:
            self.on_double_click(row_idx, self._data[row_idx])

    def get_selected(self) -> tuple[Optional[int], Optional[dict]]:
        
        if self._selected_index is not None:
            return self._selected_index, self._data[self._selected_index]
        return None, None

    def add_row(self, row_data: dict) -> None:
        
        self._data.append(row_data)
        self._create_row(len(self._data) - 1, row_data)

    def update_row(self, row_idx: int, row_data: dict) -> None:
        
        if 0 <= row_idx < len(self._data):
            self._data[row_idx] = row_data

            old_frame = self._row_frames[row_idx]
            old_frame.destroy()
            self._row_frames[row_idx] = self._create_row(row_idx, row_data)

    def delete_row(self, row_idx: int) -> None:
        
        if 0 <= row_idx < len(self._data):
            self._row_frames[row_idx].destroy()
            self._row_frames.pop(row_idx)
            self._data.pop(row_idx)

            for i, frame in enumerate(self._row_frames):
                frame.destroy()
            self._row_frames.clear()
            self._build_rows()


            if self._selected_index == row_idx:
                self._selected_index = None
                self._selected_frame = None


class ModernTableCard(ctk.CTkFrame):
    
    def __init__(
        self,
        parent: Any,
        title: Optional[str] = None,
        columns: Optional[list[dict]] = None,
        table_height: int = 400,
        **kwargs,
    ) -> None:
        kwargs.setdefault("fg_color", "gray17")
        kwargs.setdefault("corner_radius", 12)

        super().__init__(parent, **kwargs)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)


        if title:
            self.title_frame = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
            self.title_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))

            self.title_label = ctk.CTkLabel(
                self.title_frame,
                text=title,
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color="white",
                fg_color="transparent",
            )
            self.title_label.pack(side="left")


        self.table_container = ctk.CTkFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
        )
        self.table_container.grid(
            row=1 if title else 0,
            column=0,
            sticky="nsew",
            padx=16,
            pady=(8 if title else 16, 16),
        )
        self.table_container.columnconfigure(0, weight=1)
        self.table_container.rowconfigure(0, weight=1)


        self.table: Optional[ModernTable] = None
        if columns:
            self.table = ModernTable(
                self.table_container,
                columns=columns,
            )
            self.table.grid(row=0, column=0, sticky="nsew")

    def set_data(self, data: list[dict]) -> None:
        
        if self.table:
            self.table.set_data(data)

    def get_selected(self) -> tuple[Optional[int], Optional[dict]]:
        
        if self.table:
            return self.table.get_selected()
        return None, None
