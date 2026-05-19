from __future__ import annotations

import tkinter as tk
from tkinter import scrolledtext, ttk
from typing import Callable

from ui.rounded_button import RoundedButton
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    BUTTON_RADIUS,
    CONTROL_GAP,
    DANGER_COLOR,
    FONT_BUTTON,
    TEXT_SECONDARY,
)

ACCENT_TEXT = "#1e1b4b"


class ParserTab:

    def __init__(
        self,
        parent: tk.Widget,
        resume_dir: str,
        on_start: Callable[[], None],
        on_stop: Callable[[], None],
    ):
        self._on_start = on_start
        self._on_stop = on_stop
        self._build(parent, resume_dir)


    def _build(self, parent: tk.Widget, resume_dir: str) -> None:
        self._container = tk.Frame(parent, bg="#ffffff")
        self._container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        container = self._container

        header = tk.Frame(container, bg="#ffffff")
        header.pack(fill=tk.X, pady=(0, 16))
        ttk.Label(
            header,
            text="HH.ru Парсер PDF резюме",
            font=("Segoe UI", 18, "bold"),
            foreground=ACCENT_PRIMARY,
            background="#ffffff",
        ).pack()
        self._resume_dir_label = ttk.Label(
            header,
            text=f"Папка: {resume_dir}",
            font=("Segoe UI", 10),
            foreground=TEXT_SECONDARY,
            background="#ffffff",
        )
        self._resume_dir_label.pack(pady=(5, 0))

        ttk.Label(
            container,
            text="Управление",
            font=("Segoe UI", 10, "bold"),
            foreground=ACCENT_PRIMARY,
            background="#ffffff",
        ).pack(anchor=tk.W, pady=(0, 6))
        controls = tk.Frame(container, bg="#ffffff")
        controls.pack(fill=tk.X, pady=(0, 12))
        controls.columnconfigure(0, weight=1)
        controls.columnconfigure(1, weight=1)

        self.start_btn = RoundedButton(
            controls,
            text="ВКЛЮЧИТЬ",
            command=self._on_start,
            width=220,
            height=44,
            radius=BUTTON_RADIUS,
            bg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            border_color=ACCENT_PRIMARY,
            hover_border_color=ACCENT_PRIMARY_DARK,
            disabled_border_color="#edf2f0",
            font=FONT_BUTTON,
        )
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=CONTROL_GAP, pady=(0, 8))

        self.stop_btn = RoundedButton(
            controls,
            text="ВЫКЛЮЧИТЬ",
            command=self._on_stop,
            width=220,
            height=44,
            radius=BUTTON_RADIUS,
            bg_color=DANGER_COLOR,
            hover_color="#e23b3b",
            disabled_color="#edf2f0",
            border_color="#af2b2b",
            hover_border_color="#af2b2b",
            disabled_border_color="#edf2f0",
            font=FONT_BUTTON,
        )
        self.stop_btn.set_state(tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, sticky="ew", padx=CONTROL_GAP, pady=(0, 8))

        self.status_label = ttk.Label(
            controls,
            text="Остановлен",
            font=("Segoe UI", 11, "bold"),
            foreground="#dc2626",
            anchor="center",
            background="#ffffff",
        )
        self.status_label.grid(row=1, column=0, columnspan=2, sticky="ew")

        ttk.Label(
            container,
            text="Прогресс цикла",
            font=("Segoe UI", 10, "bold"),
            foreground=ACCENT_PRIMARY,
            background="#ffffff",
        ).pack(anchor=tk.W, pady=(0, 6))
        progress_frame = tk.Frame(container, bg="#ffffff")
        progress_frame.pack(fill=tk.X, pady=(0, 12))

        self.phase_label = ttk.Label(
            progress_frame,
            text="Ожидание запуска",
            font=("Segoe UI", 10, "bold"),
            foreground=ACCENT_TEXT,
            background="#ffffff",
        )
        self.phase_label.pack(anchor=tk.W, pady=(0, 8))

        self.wait_label = ttk.Label(
            progress_frame,
            text="До следующего запуска: --:--:--",
            font=("Segoe UI", 9),
            foreground=TEXT_SECONDARY,
            background="#ffffff",
        )
        self.wait_label.pack(anchor=tk.W, pady=(0, 8))

        self.vacancy_progress_label = ttk.Label(
            progress_frame,
            text="Вакансии: 0/0",
            font=("Segoe UI", 9),
            foreground=ACCENT_TEXT,
            background="#ffffff",
        )
        self.vacancy_progress_label.pack(anchor=tk.W)
        self.vacancy_bar = ttk.Progressbar(
            progress_frame,
            orient=tk.HORIZONTAL,
            mode="determinate",
            maximum=1,
            value=0,
            style="Vacancy.Horizontal.TProgressbar",
        )
        self.vacancy_bar.pack(fill=tk.X, pady=(2, 8))

        self.resume_progress_label = ttk.Label(
            progress_frame,
            text="Резюме: обработано 0/0 · файлов 0",
            font=("Segoe UI", 9),
            background="#ffffff",
        )
        self.resume_progress_label.pack(anchor=tk.W)
        self.resume_bar = ttk.Progressbar(
            progress_frame,
            orient=tk.HORIZONTAL,
            mode="determinate",
            maximum=1,
            value=0,
        )
        self.resume_bar.pack(fill=tk.X, pady=(2, 0))

        ttk.Label(
            container,
            text="Логи работы",
            font=("Segoe UI", 10, "bold"),
            foreground=ACCENT_PRIMARY,
            background="#ffffff",
        ).pack(anchor=tk.W, pady=(0, 6))
        log_frame = tk.Frame(container, bg="#ffffff")
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=15,
            font=("Consolas", 9),
            bg="#f8fafb",
            fg=ACCENT_TEXT,
            selectbackground=ACCENT_PRIMARY,
            selectforeground="#ffffff",
            borderwidth=1,
            relief="solid",
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)


    def set_resume_dir(self, resume_dir: str) -> None:
        self._resume_dir_label.config(text=f"Папка: {resume_dir}")

    def set_running(self, running: bool) -> None:
        if running:
            self.start_btn.set_state(tk.DISABLED)
            self.stop_btn.set_state(tk.NORMAL)
            self.status_label.config(text="Работает", foreground=ACCENT_PRIMARY)
        else:
            self.start_btn.set_state(tk.NORMAL)
            self.stop_btn.set_state(tk.DISABLED)
            self.status_label.config(text="Остановлен", foreground=DANGER_COLOR)

    def append_log(self, message: str) -> None:
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)

    def reset_progress(self) -> None:
        self.set_phase("Подготовка")
        self.set_vacancy_progress(0, 0)
        self.set_resume_progress(0, 0, 0)

    def set_phase(self, text: str) -> None:
        self.phase_label.config(text=text)

    def set_vacancy_progress(self, done: int, total: int) -> None:
        total_safe = max(total, 1)
        self.vacancy_bar.config(maximum=total_safe)
        self.vacancy_bar.config(value=min(done, total_safe))
        self.vacancy_progress_label.config(text=f"Вакансии: {done}/{total}")

    def set_resume_progress(self, done: int, total: int, output_files: int) -> None:
        total_safe = max(total, 1)
        self.resume_bar.config(maximum=total_safe)
        self.resume_bar.config(value=min(done, total_safe))
        self.resume_progress_label.config(
            text=f"Резюме: обработано {done}/{total} · файлов {output_files}"
        )

    def set_wait_countdown(self, text: str) -> None:
        self.wait_label.config(text=f"До следующего запуска: {text}")

    def winfo_exists(self) -> bool:
        
        try:
            return self._container.winfo_exists()
        except tk.TclError:
            return False

