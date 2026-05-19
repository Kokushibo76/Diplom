from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, scrolledtext
import customtkinter as ctk

from app.extractor import extract_archive

try:
    from tkinterdnd2 import DND_FILES
    _DND_AVAILABLE = True
except ImportError:
    _DND_AVAILABLE = False

_DEFAULT_DEST = Path.home() / "Desktop" / "Resume"
ACCENT_PRIMARY = "#4f46e5"
ACCENT_PRIMARY_DARK = "#4338ca"


class DistributionTabModern:

    def __init__(self, parent, config):
        self.parent = parent
        self.config = config
        self._files: list[str] = []

        self._build_ui()

    def _build_ui(self) -> None:

        container = ctk.CTkFrame(self.parent, fg_color="#ffffff", corner_radius=8)
        container.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)


        title = ctk.CTkLabel(
            container,
            text="Распределение резюме",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e293b"
        )
        title.pack(pady=(16, 8))

        subtitle = ctk.CTkLabel(
            container,
            text="Перетащите ZIP-архивы или выберите их вручную",
            font=ctk.CTkFont(size=11),
            text_color="#64748b"
        )
        subtitle.pack(pady=(0, 16))


        main_content = ctk.CTkFrame(container, fg_color="transparent")
        main_content.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 12))


        files_block = ctk.CTkFrame(main_content, fg_color="#ffffff", corner_radius=8, border_width=1, border_color="#e2e8f0")
        files_block.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

        files_label = ctk.CTkLabel(
            files_block,
            text="ZIP-архивы",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#334155"
        )
        files_label.pack(pady=(12, 8))


        listbox_frame = tk.Frame(files_block, bg="#ffffff")
        listbox_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self._listbox = tk.Listbox(
            listbox_frame,
            height=8,
            selectmode=tk.SINGLE,
            font=("Segoe UI", 10),
            bg="#f8fafc",
            fg="#475569",
            selectbackground="#3b82f6",
            selectforeground="#ffffff",
            borderwidth=1,
            relief="solid",
            highlightthickness=0
        )
        self._listbox.pack(fill=tk.BOTH, expand=True)
        self._setup_dnd()


        path_block = ctk.CTkFrame(main_content, fg_color="#ffffff", corner_radius=8, border_width=1, border_color="#e2e8f0")
        path_block.pack(fill=tk.X, pady=(0, 12))

        path_label = ctk.CTkLabel(
            path_block,
            text="Папка для распаковки",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#334155"
        )
        path_label.pack(pady=(12, 8))

        path_row = ctk.CTkFrame(path_block, fg_color="transparent")
        path_row.pack(fill=tk.X, padx=12, pady=(0, 12))

        self._dest_var = tk.StringVar(value=str(_DEFAULT_DEST))
        self._dest_entry = ctk.CTkEntry(
            path_row,
            textvariable=self._dest_var,
            font=ctk.CTkFont(size=11),
            height=32,
            corner_radius=6,
            border_width=1,
            border_color="#cbd5e1",
            fg_color="#f8fafc"
        )
        self._dest_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        browse_btn = ctk.CTkButton(
            path_row,
            text="Обзор",
            command=self._browse_dest,
            width=80,
            height=32,
            font=ctk.CTkFont(size=10, weight="bold"),
            corner_radius=6,
            fg_color=("#3b82f6", "#2563eb"),
            hover_color=("#2563eb", "#1d4ed8"),
            text_color="#ffffff"
        )
        browse_btn.pack(side=tk.LEFT, padx=(8, 0))


        actions = ctk.CTkFrame(container, fg_color="transparent")
        actions.pack(fill=tk.X, padx=16, pady=(0, 8))

        actions_row = ctk.CTkFrame(actions, fg_color="transparent")
        actions_row.pack(expand=True)

        pick_btn = ctk.CTkButton(
            actions_row,
            text="Выбрать архивы",
            command=self._browse_files,
            width=160,
            height=36,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            fg_color=(ACCENT_PRIMARY, ACCENT_PRIMARY),
            hover_color=(ACCENT_PRIMARY_DARK, ACCENT_PRIMARY_DARK),
            text_color="#ffffff"
        )
        pick_btn.pack(side=tk.LEFT, padx=(0, 8))

        clear_btn = ctk.CTkButton(
            actions_row,
            text="Очистить",
            command=self._clear,
            width=160,
            height=36,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=6,
            fg_color=("#ef4444", "#dc2626"),
            hover_color=("#dc2626", "#b91c1c"),
            text_color="#ffffff"
        )
        clear_btn.pack(side=tk.LEFT)


        self._status = ctk.CTkLabel(
            container,
            text="Готов к работе",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=ACCENT_PRIMARY
        )
        self._status.pack(pady=(0, 12))


        log_frame = ctk.CTkFrame(container, fg_color="#f8fafc", corner_radius=6)
        log_frame.pack(fill=tk.X, padx=16, pady=(0, 16))

        log_header = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_header.pack(fill=tk.X, padx=12, pady=(8, 4))

        log_label = ctk.CTkLabel(
            log_header,
            text="Логи",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#64748b"
        )
        log_label.pack()

        log_container = tk.Frame(log_frame, bg="#f8fafc")
        log_container.pack(fill=tk.X, padx=12, pady=(0, 8))

        self._log_text = scrolledtext.ScrolledText(
            log_container,
            height=8,
            font=("Consolas", 9),
            bg="#ffffff",
            fg="#64748b",
            selectbackground="#3b82f6",
            selectforeground="#ffffff",
            borderwidth=1,
            relief="solid",
            highlightthickness=0
        )
        self._log_text.pack(fill=tk.X)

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
            self._log_message(f"Критическая ошибка: {e}", error=True)
            self._set_status("Ошибка обработки", error=True)

    def _browse_dest(self) -> None:
        path = filedialog.askdirectory(title="Выберите папку для распаковки")
        if path:
            self._dest_var.set(path)

    def _log(self, message: str, warning: bool = False) -> None:
        self._log_message(message, warning=warning)

    def _log_message(self, message: str, warning: bool = False, error: bool = False) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        if error:
            line = f"[{timestamp}] [ERROR] {message}\n"
        elif warning:
            line = f"[{timestamp}] [WARNING] {message}\n"
        else:
            line = f"[{timestamp}] {message}\n"

        def _update() -> None:

            self._log_text.tag_configure("warning", foreground="#d97706")
            self._log_text.tag_configure("info", foreground=ACCENT_PRIMARY)
            self._log_text.tag_configure("error", foreground="#dc2626")


            if error:
                tag = "error"
            elif warning:
                tag = "warning"
            else:
                tag = "info"
            self._log_text.insert(tk.END, line, tag)
            self._log_text.see(tk.END)

        self.parent.after(0, _update)

    def _set_status(self, text: str, error: bool = False, warning: bool = False) -> None:
        def _update() -> None:
            if error:
                self._status.configure(text=text, text_color="#dc2626")
            elif warning:
                self._status.configure(text=text, text_color="#d97706")
            else:
                self._status.configure(text=text, text_color=ACCENT_PRIMARY)

        self.parent.after(0, _update)


class DistributionTab(DistributionTabModern):
    def __init__(self, parent, config):

        ctk_parent = tk.Frame(parent, bg="#f8f9fa")
        ctk_parent.pack(fill=tk.BOTH, expand=True)


        self.modern = DistributionTabModern(ctk_parent, config)


        self.parent = parent
        self.config = config
