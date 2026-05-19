from __future__ import annotations

import ctypes
import math
import sys
import threading
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

from app.extractor import extract_archive
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry
from ui.styles import apply as apply_styles

try:
    from tkinterdnd2 import DND_FILES

    _DND_AVAILABLE = True
except ImportError:
    _DND_AVAILABLE = False

_DEFAULT_DEST = Path.home() / "Desktop" / "Resume"
BORDER_GRAY = "#e2e8e6"
ACCENT_PRIMARY = "#4f46e5"
ACCENT_PRIMARY_DARK = "#4338ca"
ACCENT_TEXT = "#1e1b4b"
TEXT_SECONDARY = "#6b7280"
STATUS_WARNING = "#7c3aed"


class DistributionWindow:
    WINDOW_WIDTH = 850
    WINDOW_HEIGHT = 620

    def __init__(self, root: tk.Tk):
        self.root = root
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._drag_enabled = False
        self._set_windows_app_id()
        root.withdraw()
        root.overrideredirect(True)
        root.title("Распределение резюме")
        root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        root.configure(bg="#ffffff")
        root.bind("<Escape>", lambda _e: root.destroy())

        apply_styles(ttk.Style())
        self._build_ui()
        self._bind_window_drag()
        self._place_bottom_right()
        self._apply_rounded_corners(24)
        self._show_in_taskbar(show=True)
        root.after(200, self._raise_overlays)


    def _build_ui(self) -> None:
        self._close_btn = tk.Canvas(
            self.root,
            width=28,
            height=28,
            bg="#ffffff",
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self._close_btn.place(relx=1.0, x=-26, y=26, anchor="ne")
        self._close_btn.bind("<Button-1>", lambda _e: self._close_window())
        self._close_btn.bind("<Configure>", lambda _e: self._draw_close_button())
        self._draw_close_button()

        container = ttk.Frame(self.root)
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=(16, 50))

        header = ttk.Frame(container)
        header.pack(fill=tk.X, pady=(4, 16))
        ttk.Label(
            header,
            text="Распределение резюме",
            font=("Segoe UI", 18, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack()
        ttk.Label(
            header,
            text="Перетащите ZIP-архивы или выберите их вручную",
            font=("Segoe UI", 10),
            foreground=TEXT_SECONDARY,
        ).pack(pady=(5, 0))

        files_block = ttk.Frame(container)
        files_block.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        ttk.Label(files_block, text="ZIP-архивы", style="Section.TLabel").pack(anchor="w")

        self._listbox = tk.Listbox(
            files_block,
            height=8,
            selectmode=tk.SINGLE,
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg=ACCENT_TEXT,
            selectbackground=ACCENT_PRIMARY,
            selectforeground="#ffffff",
            borderwidth=1,
            relief="solid",
            highlightthickness=0,
        )
        self._listbox.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        self._setup_dnd()

        path_block = ttk.Frame(container)
        path_block.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(path_block, text="Папка для распаковки", style="Section.TLabel").pack(anchor="w")

        path_row = ttk.Frame(path_block)
        path_row.pack(fill=tk.X, pady=(6, 0))
        self._dest_var = tk.StringVar(value=str(_DEFAULT_DEST))
        self._dest_entry = RoundedEntry(path_row, textvariable=self._dest_var, width_chars=65)
        self._dest_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._dest_entry.entry.bind("<Button-3>", lambda e: self._entry_menu(e, self._dest_entry.entry))

        browse_btn = RoundedButton(
            path_row,
            text="ОБЗОР",
            command=self._browse_dest,
            width=110,
            height=34,
            radius=10,
            bg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            border_color=ACCENT_PRIMARY,
            hover_border_color=ACCENT_PRIMARY_DARK,
            disabled_border_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
            font=("Segoe UI", 9, "bold"),
        )
        browse_btn.pack(side=tk.LEFT, padx=(8, 0))

        actions = ttk.Frame(container)
        actions.pack(fill=tk.X, pady=(2, 10))
        actions_inner = ttk.Frame(actions)
        actions_inner.pack(anchor="center")
        pick_btn = RoundedButton(
            actions_inner,
            text="ВЫБРАТЬ АРХИВЫ",
            command=self._browse_files,
            width=220,
            height=40,
            radius=12,
            bg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            border_color=ACCENT_PRIMARY,
            hover_border_color=ACCENT_PRIMARY_DARK,
            disabled_border_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
            font=("Segoe UI", 9, "bold"),
        )
        pick_btn.pack(side=tk.LEFT, padx=(0, 8))
        clear_btn = RoundedButton(
            actions_inner,
            text="ОЧИСТИТЬ СПИСОК",
            command=self._clear,
            width=220,
            height=40,
            radius=12,
            bg_color="#ffffff",
            hover_color="#eef2ff",
            border_color=BORDER_GRAY,
            hover_border_color=BORDER_GRAY,
            disabled_border_color=BORDER_GRAY,
            text_color=ACCENT_TEXT,
            font=("Segoe UI", 9, "bold"),
        )
        clear_btn.pack(side=tk.LEFT)

        self._status = ttk.Label(
            container,
            text="Готов к работе",
            font=("Segoe UI", 10),
            foreground=ACCENT_PRIMARY,
        )
        self._status.pack(pady=(0, 10))

        log_block = ttk.Frame(container)
        log_block.pack(fill=tk.BOTH, expand=True)
        ttk.Label(log_block, text="Логи операций", style="Section.TLabel").pack(anchor="w")
        self._log_text = scrolledtext.ScrolledText(
            log_block,
            height=8,
            font=("Consolas", 9),
            bg="#f8fafb",
            fg=ACCENT_TEXT,
            selectbackground=ACCENT_PRIMARY,
            selectforeground="#ffffff",
            borderwidth=1,
            relief="solid",
        )
        self._log_text.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        self._minimize_handle = tk.Canvas(
            self.root,
            height=25,
            bg=ACCENT_PRIMARY,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._minimize_handle.place(relx=0.0, rely=1.0, relwidth=1.0, anchor="sw")
        self._draw_minimize_handle()
        self._minimize_handle.bind("<Button-1>", lambda _e: self._minimize_window())
        self._minimize_handle.bind("<Configure>", lambda _e: self._draw_minimize_handle())

        self.root.bind("<Configure>", lambda _e: self._raise_overlays(), add="+")
        self._raise_overlays()


    def _draw_close_button(self) -> None:
        c = self._close_btn
        c.delete("all")
        w = int(c.winfo_width() or c.cget("width"))
        h = int(c.winfo_height() or c.cget("height"))
        pad = 1.5
        cx, cy = w / 2, h / 2
        radius = max(1.0, min(w, h) / 2 - pad)
        points: list[float] = []
        for i in range(64):
            angle = (2 * math.pi * i) / 64
            points.extend([cx + radius * math.cos(angle), cy + radius * math.sin(angle)])
        cross_pad = max(7, int(min(w, h) * 0.28))
        c.create_polygon(
            points,
            fill="#dc2626",
            outline="#991b1b",
            width=1,
            smooth=True,
            splinesteps=36,
        )
        c.create_line(
            cross_pad,
            cross_pad,
            w - cross_pad,
            h - cross_pad,
            fill="#ffffff",
            width=2,
            capstyle=tk.ROUND,
        )
        c.create_line(
            w - cross_pad,
            cross_pad,
            cross_pad,
            h - cross_pad,
            fill="#ffffff",
            width=2,
            capstyle=tk.ROUND,
        )

    def _draw_minimize_handle(self) -> None:
        c = self._minimize_handle
        c.delete("all")
        w = int(c.winfo_width() or c.cget("width"))
        h = int(c.winfo_height() or c.cget("height"))
        c.configure(bg=ACCENT_PRIMARY)

        center_y = h / 2
        line_w = min(320, max(180, int(w * 0.50)))
        line_x1 = (w - line_w) / 2
        line_x2 = (w + line_w) / 2
        c.create_line(line_x1, center_y, line_x2, center_y, fill="#ffffff", width=2, capstyle=tk.ROUND)

    def _close_window(self) -> None:
        self.root.destroy()

    def _minimize_window(self) -> None:
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self._on_restore_once, add="+")

    def _bind_window_drag(self) -> None:
        self.root.bind("<ButtonPress-1>", self._start_window_drag, add="+")
        self.root.bind("<B1-Motion>", self._on_window_drag, add="+")
        self.root.bind("<ButtonRelease-1>", self._stop_window_drag, add="+")

    def _start_window_drag(self, event) -> None:
        widget = event.widget
        if widget in {self._close_btn, self._minimize_handle}:
            self._drag_enabled = False
            return
        blocked_widgets = (tk.Entry, tk.Text, tk.Listbox, ttk.Entry, ttk.Button, ttk.Checkbutton)
        if isinstance(widget, blocked_widgets):
            self._drag_enabled = False
            return
        self._drag_offset_x = event.x_root - self.root.winfo_x()
        self._drag_offset_y = event.y_root - self.root.winfo_y()
        self._drag_enabled = True

    def _on_window_drag(self, event) -> None:
        if not self._drag_enabled:
            return
        new_x = event.x_root - self._drag_offset_x
        new_y = event.y_root - self._drag_offset_y
        self.root.geometry(f"+{new_x}+{new_y}")

    def _stop_window_drag(self, _event) -> None:
        self._drag_enabled = False

    def _on_restore_once(self, _event=None) -> None:
        if self.root.state() != "normal":
            return
        self.root.overrideredirect(True)
        self._place_bottom_right()
        self._apply_rounded_corners(24)
        self._show_in_taskbar()
        self._raise_overlays()
        self.root.unbind("<Map>")

    def _raise_overlays(self) -> None:
        try:
            self._close_btn.place_configure(relx=1.0, x=-5, y=4, anchor="ne")
            self._minimize_handle.place_configure(relx=0.0, rely=1.0, relwidth=1.0, anchor="sw")
            tk.Misc.lift(self._close_btn)
            tk.Misc.lift(self._minimize_handle)
        except Exception:
            pass

    def _place_bottom_right(self) -> None:
        self.root.update_idletasks()
        left, top, right, bottom = self._get_work_area()
        margin_x = 12
        margin_y = 12
        x = max(left, right - self.WINDOW_WIDTH - margin_x)
        y = max(top, bottom - self.WINDOW_HEIGHT - margin_y)
        self.root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}+{x}+{y}")

    @staticmethod
    def _get_work_area() -> tuple[int, int, int, int]:
        rect = wintypes.RECT()
        SPI_GETWORKAREA = 0x0030
        ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
        return rect.left, rect.top, rect.right, rect.bottom

    def _apply_rounded_corners(self, radius: int) -> None:
        try:
            hwnd = self.root.winfo_id()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius, radius)
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
        except Exception:
            pass

    @staticmethod
    def _set_windows_app_id() -> None:
        if sys.platform != "win32":
            return
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "HHruRedux.Distribution"
            )
        except Exception:
            pass

    def _show_in_taskbar(self, show: bool = False) -> None:
        if sys.platform != "win32":
            if show:
                self.root.deiconify()
            return
        try:
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080

            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)

            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            SWP_FRAMECHANGED = 0x0020
            ctypes.windll.user32.SetWindowPos(
                hwnd,
                0,
                0,
                0,
                0,
                0,
                SWP_NOMOVE
                | SWP_NOSIZE
                | SWP_NOZORDER
                | SWP_NOACTIVATE
                | SWP_FRAMECHANGED,
            )
        except Exception:
            pass
        if show:
            self.root.deiconify()


    def _setup_dnd(self) -> None:
        if not _DND_AVAILABLE:
            return
        try:
            self._listbox.drop_target_register(DND_FILES)
            self._listbox.dnd_bind("<<Drop>>", self._on_drop)
        except Exception as e:
            self._log(f"DnD недоступен: {e}", warning=True)

    def _on_drop(self, event) -> None:
        try:
            paths = self.root.tk.splitlist(event.data)
            for path in paths:
                self._add_file(Path(path))
        except Exception as e:
            self._log(f"Ошибка DnD: {e}", warning=True)


    def _browse_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Выберите ZIP-архивы",
            filetypes=[("ZIP файлы", "*.zip")],
        )
        for p in paths:
            self._add_file(Path(p))

    def _add_file(self, path: Path) -> None:
        if path.suffix.lower() != ".zip":
            self._log(f"Не ZIP-файл: {path.name}", warning=True)
            return
        if str(path) in getattr(self, "_files", []):
            return
        if not hasattr(self, "_files"):
            self._files: list[str] = []
        self._files.append(str(path))
        self._listbox.insert(tk.END, path.name)
        self._log(f"Добавлен: {path.name}")
        threading.Thread(target=self._process, args=(path,), daemon=True).start()

    def _clear(self) -> None:
        self._files = []
        self._listbox.delete(0, tk.END)
        self._log("Список очищен")
        self._set_status("Список очищен")


    def _process(self, archive_path: Path) -> None:
        dest_root = Path(self._dest_var.get().strip())
        if not dest_root:
            self._log("Не указана папка для распаковки", warning=True)
            self._set_status("Ошибка: укажите папку", error=True)
            return

        self._set_status(f"Обработка {archive_path.name}...", warning=True)
        self._log(f"Начало обработки: {archive_path.name}")

        try:
            stats = extract_archive(archive_path, dest_root, on_progress=self._log)
            summary = (
                f"Готово: {stats.processed} извлечено"
                + (f", {stats.skipped} пропущено" if stats.skipped else "")
                + (f", {stats.errors} ошибок" if stats.errors else "")
            )
            self._log(summary)
            self._set_status(summary)
        except Exception as e:
            self._log(f"Ошибка: {e}", warning=True)
            self._set_status("Ошибка обработки", error=True)


    def _browse_dest(self) -> None:
        path = filedialog.askdirectory(title="Выберите папку для распаковки")
        if path:
            self._dest_var.set(path)

    def _log(self, message: str, warning: bool = False) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}\n"

        def _update() -> None:
            self._log_text.insert(tk.END, line)
            self._log_text.see(tk.END)

        self.root.after(0, _update)

    def _set_status(self, text: str, error: bool = False, warning: bool = False) -> None:
        color = "#b91c1c" if error else STATUS_WARNING if warning else ACCENT_PRIMARY
        self.root.after(0, lambda: self._status.config(text=text, foreground=color))

    def _entry_menu(self, event, entry: tk.Entry) -> None:
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Копировать", command=lambda: (self.root.clipboard_clear(), self.root.clipboard_append(entry.get())))
        menu.add_command(label="Вставить", command=lambda: (entry.delete(0, tk.END), entry.insert(0, self.root.clipboard_get())))
        menu.add_command(label="Очистить", command=lambda: entry.delete(0, tk.END))
        menu.tk_popup(event.x_root, event.y_root)


