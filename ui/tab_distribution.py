from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

from app.extractor import extract_archive
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry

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


class DistributionTab:

    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self._files: list[str] = []

        self._build_ui()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.parent)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        header = ttk.Frame(container)
        header.pack(fill=tk.X, pady=(0, 16))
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
        ttk.Label(files_block, text="ZIP-архивы", font=("Segoe UI", 12, "bold")).pack(anchor="w")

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
        ttk.Label(path_block, text="Папка для распаковки", font=("Segoe UI", 12, "bold")).pack(anchor="w")

        path_row = ttk.Frame(path_block)
        path_row.pack(fill=tk.X, pady=(6, 0))
        self._dest_var = tk.StringVar(value=str(_DEFAULT_DEST))
        self._dest_entry = RoundedEntry(path_row, textvariable=self._dest_var, width_chars=65)
        self._dest_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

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
        ttk.Label(log_block, text="Логи операций", font=("Segoe UI", 12, "bold")).pack(anchor="w")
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
            paths = self.parent.tk.splitlist(event.data)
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
        if str(path) in self._files:
            return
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

        self.parent.after(0, _update)

    def _set_status(self, text: str, error: bool = False, warning: bool = False) -> None:
        color = "#b91c1c" if error else STATUS_WARNING if warning else ACCENT_PRIMARY
        self.parent.after(0, lambda: self._status.config(text=text, foreground=color))
