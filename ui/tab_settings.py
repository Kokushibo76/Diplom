from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable
import customtkinter as ctk

from app.config import Config, FilterConfig
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry
from ui.ui_style_guide import ACCENT_PRIMARY, BORDER_COLOR, BUTTON_HEIGHT, BUTTON_RADIUS, FONT_BUTTON

BORDER_GRAY = BORDER_COLOR


CITY_OPTIONS = [
    "Москва",
    "Санкт-Петербург",
    "Вышний Волочёк",
    "Нижний Новгород",
]

WORK_FORMAT_OPTIONS = [
    "На месте работодателя",
    "Удалённо",
    "Гибрид",
    "Разъездной",
    "Вахта",
]

EMPLOYMENT_OPTIONS = [
    "Полная занятость",
    "Частичная занятость",
    "Проектная работа",
    "Волонтёрство",
    "Стажировка",
]


class SettingsTab:
    """Вкладка "Настройки": API и фильтры кандидатов."""

    def __init__(
        self,
        parent: tk.Widget,
        config: Config,
        on_save: Callable[[Config], None],
    ):
        self._config = config
        self._on_save = on_save
        self._vars: dict[str, tk.StringVar] = {}
        self._entries: dict[str, tk.Entry] = {}
        self._debug_var = tk.BooleanVar(value=bool(config.debug_mode))
        self._city_vars: dict[str, tk.BooleanVar] = {}
        self._work_format_vars: dict[str, tk.BooleanVar] = {}
        self._employment_vars: dict[str, tk.BooleanVar] = {}
        self._download_viewed_var = tk.BooleanVar(
            value=bool(config.filters.download_viewed_vacancies)
        )
        self._rounded_buttons: list[RoundedButton] = []
        self._build(parent)

    @staticmethod
    def _debug_bool_state(kind: str, key: str, var: tk.BooleanVar) -> None:
        try:
            print(f"[SETTINGS_UI] Toggle {kind}: {key!r} -> {bool(var.get())}")
        except Exception:
            pass

    def _on_filter_click(self, kind: str, option: str, var: tk.BooleanVar) -> None:
        
        self._debug_bool_state(kind, option, var)


    def _build(self, parent: tk.Widget) -> None:
        parent_bg = parent.cget("bg") if hasattr(parent, "cget") else "#ffffff"
        body = tk.Frame(parent, bg=parent_bg)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(8, 10))

        header = tk.Frame(body, bg=parent_bg)
        header.pack(fill=tk.X, pady=(0, 10))
        tk.Label(
            header,
            text="Настройки парсера",
            font=("Segoe UI", 18, "bold"),
            fg=ACCENT_PRIMARY,
            bg=parent_bg,
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Параметры API и фильтры кандидатов",
            font=("Segoe UI", 10),
            fg="#6b7280",
            bg=parent_bg,
        ).pack(anchor="w", pady=(2, 0))

        subtabs_row = tk.Frame(body, bg=parent_bg)
        subtabs_row.pack(fill=tk.X, pady=(0, 10))
        subtabs_inner = tk.Frame(subtabs_row, bg=parent_bg)
        subtabs_inner.pack(anchor="center", pady=(1, 2))

        self._subtab_content = tk.Frame(body, bg=parent_bg)
        self._subtab_content.pack(fill=tk.BOTH, expand=True)

        self._api_frame = tk.Frame(self._subtab_content, bg=parent_bg)
        self._filters_frame = tk.Frame(self._subtab_content, bg=parent_bg)

        self._subtab_buttons: dict[str, RoundedButton] = {}
        self._subtab_buttons["api"] = RoundedButton(
            subtabs_inner,
            text="API HH.RU",
            command=lambda: self._switch_subtab("api"),
            width=170,
            height=34,
            radius=11,
            bg_color="#ffffff",
            hover_color="#eef2ff",
            disabled_color=ACCENT_PRIMARY,
            border_color=BORDER_GRAY,
            hover_border_color=BORDER_GRAY,
            disabled_border_color=BORDER_GRAY,
            border_width=1,
            text_color="#1f2937",
            font=("Segoe UI", 9, "bold"),
        )
        self._subtab_buttons["api"].pack(side=tk.LEFT, padx=5)
        self._subtab_buttons["filters"] = RoundedButton(
            subtabs_inner,
            text="ФИЛЬТРЫ",
            command=lambda: self._switch_subtab("filters"),
            width=170,
            height=34,
            radius=11,
            bg_color="#ffffff",
            hover_color="#eef2ff",
            disabled_color=ACCENT_PRIMARY,
            border_color=BORDER_GRAY,
            hover_border_color=BORDER_GRAY,
            disabled_border_color=BORDER_GRAY,
            border_width=1,
            text_color="#1f2937",
            font=("Segoe UI", 9, "bold"),
        )
        self._subtab_buttons["filters"].pack(side=tk.LEFT, padx=5)
        self._rounded_buttons.extend(self._subtab_buttons.values())

        self._build_api_tab(self._api_frame)
        self._build_filters_tab(self._filters_frame)
        self._switch_subtab("api")

        btn_row = tk.Frame(parent, bg=parent_bg)
        btn_row.pack(pady=15)
        save_btn = RoundedButton(
            btn_row,
            text="СОХРАНИТЬ",
            command=self._save,
            width=250,
            height=BUTTON_HEIGHT,
            radius=BUTTON_RADIUS,
            bg_color=ACCENT_PRIMARY,
            hover_color="#4338ca",
            font=FONT_BUTTON,
        )
        save_btn.pack(side=tk.LEFT, padx=8)
        reset_btn = RoundedButton(
            btn_row,
            text="СБРОСИТЬ",
            command=self._reload,
            width=250,
            height=BUTTON_HEIGHT,
            radius=BUTTON_RADIUS,
            bg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=FONT_BUTTON,
        )
        reset_btn.pack(side=tk.LEFT, padx=8)
        self._rounded_buttons.extend([save_btn, reset_btn])

    def _build_api_tab(self, frame: tk.Frame) -> None:
        frame.columnconfigure(1, weight=1)
        self._row(frame, 0, "ID работодателя", "employer_id", width=30)
        self._row(frame, 1, "Токен HH", "hh_token", width=70)
        self._row(frame, 2, "Client ID", "client_id", width=70)
        self._row(frame, 3, "Client Secret", "client_secret", width=70, show="*")
        self._row(frame, 4, "Redirect URI", "redirect_uri", width=40)
        self._row(frame, 5, "Название приложения (User-Agent)", "app_name", width=40)
        self._row_with_browse(
            frame,
            6,
            "Путь выгрузки откликов",
            "output_dir",
            width=50,
            browse_cmd=self._choose_output_dir,
        )
        self._row(frame, 7, "Время сканирования (ЧЧ:ММ)", "scan_time", width=10)
        self._row(
            frame,
            8,
            "Интервал повторного сканирования (мин, 0=по времени)",
            "repeat_interval_minutes",
            width=10,
        )
        tk.Label(
            frame,
            text="Режим отладки:",
            bg=frame.cget("bg"),
            fg="#374151",
            font=("Segoe UI", 10),
        ).grid(row=9, column=0, sticky="w", padx=10, pady=6)
        ctk.CTkCheckBox(
            frame,
            text="Включить подробный лог API (URL, статус, время)",
            variable=self._debug_var,
            checkbox_width=18,
            checkbox_height=18,
        ).grid(row=9, column=1, sticky="w", padx=10, pady=6)

    def _build_filters_tab(self, frame: ttk.Frame) -> None:
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        city_group = ctk.CTkFrame(frame, fg_color="transparent")
        city_group.grid(row=0, column=0, sticky="nsew", padx=(10, 6), pady=6)
        ttk.Label(city_group, text="Города").grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 6))
        for i, option in enumerate(CITY_OPTIONS):
            var = tk.BooleanVar(value=option in self._config.filters.cities)
            self._city_vars[option] = var
            var.trace_add("write", lambda *_a, o=option, v=var: self._debug_bool_state("city", o, v))
            ctk.CTkCheckBox(
                city_group,
                text=option,
                variable=var,
                command=lambda o=option, v=var: self._on_filter_click("city", o, v),
                checkbox_width=18,
                checkbox_height=18,
            ).grid(
                row=1 + (i // 2), column=i % 2, sticky="w", padx=8, pady=2
            )

        work_group = ctk.CTkFrame(frame, fg_color="transparent")
        work_group.grid(row=0, column=1, sticky="nsew", padx=(6, 10), pady=6)
        ttk.Label(work_group, text="Форматы работы").grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 6))
        for i, option in enumerate(WORK_FORMAT_OPTIONS):
            var = tk.BooleanVar(value=option in self._config.filters.work_formats)
            self._work_format_vars[option] = var
            var.trace_add("write", lambda *_a, o=option, v=var: self._debug_bool_state("work_format", o, v))
            ctk.CTkCheckBox(
                work_group,
                text=option,
                variable=var,
                command=lambda o=option, v=var: self._on_filter_click("work_format", o, v),
                checkbox_width=18,
                checkbox_height=18,
            ).grid(
                row=1 + (i // 2), column=i % 2, sticky="w", padx=8, pady=2
            )

        emp_group = ctk.CTkFrame(frame, fg_color="transparent")
        emp_group.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=10, pady=6)
        ttk.Label(emp_group, text="Тип занятости").grid(row=0, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 6))
        for i, option in enumerate(EMPLOYMENT_OPTIONS):
            var = tk.BooleanVar(value=option in self._config.filters.employment_types)
            self._employment_vars[option] = var
            var.trace_add("write", lambda *_a, o=option, v=var: self._debug_bool_state("employment", o, v))
            ctk.CTkCheckBox(
                emp_group,
                text=option,
                variable=var,
                command=lambda o=option, v=var: self._on_filter_click("employment", o, v),
                checkbox_width=18,
                checkbox_height=18,
            ).grid(
                row=1 + (i // 2), column=i % 2, sticky="w", padx=8, pady=2
            )

        extra_group = ctk.CTkFrame(frame, fg_color="transparent")
        extra_group.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=10, pady=6)
        ttk.Label(extra_group, text="Дополнительно").grid(row=0, column=0, sticky="w", padx=8, pady=(0, 6))
        ctk.CTkCheckBox(
            extra_group,
            text="Скачивать просмотренные вакансии",
            variable=self._download_viewed_var,
            command=lambda: print(
                f"[SETTINGS_UI] Toggle extra: 'download_viewed_vacancies' -> {bool(self._download_viewed_var.get())}"
            ),
            checkbox_width=18,
            checkbox_height=18,
        ).grid(row=1, column=0, sticky="w", padx=8, pady=2)

    def _switch_subtab(self, key: str) -> None:
        if key == "api":
            self._filters_frame.pack_forget()
            self._api_frame.pack(fill=tk.BOTH, expand=True)
        else:
            self._api_frame.pack_forget()
            self._filters_frame.pack(fill=tk.BOTH, expand=True)
        for tab_key, btn in self._subtab_buttons.items():
            if tab_key == key:
                btn.set_state(tk.DISABLED)
                btn.set_palette(
                    disabled_color=ACCENT_PRIMARY,
                    disabled_border_color=BORDER_GRAY,
                    text_color="#ffffff",
                )
            else:
                btn.set_state(tk.NORMAL)
                btn.set_palette(
                    bg_color="#ffffff",
                    hover_color="#eef2ff",
                    border_color=BORDER_GRAY,
                    hover_border_color=BORDER_GRAY,
                    text_color="#1f2937",
                )

    def _row(
        self,
        frame: tk.Frame,
        row: int,
        label: str,
        key: str,
        width: int = 30,
        show: str | None = None,
    ) -> RoundedEntry:
        tk.Label(
            frame, text=f"{label}:", bg=frame.cget("bg"), fg="#374151", font=("Segoe UI", 10)
        ).grid(row=row, column=0, sticky="w", padx=10, pady=6)
        var = tk.StringVar(value=self._get_value(key))
        self._vars[key] = var
        entry = RoundedEntry(frame, textvariable=var, width_chars=width, show=show or "")
        entry.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        self._entries[key] = entry.entry
        self._bind_clipboard(entry.entry)
        return entry

    def _row_with_browse(
        self,
        frame: tk.Frame,
        row: int,
        label: str,
        key: str,
        width: int,
        browse_cmd: Callable[[], None],
    ) -> None:
        tk.Label(
            frame, text=f"{label}:", bg=frame.cget("bg"), fg="#374151", font=("Segoe UI", 10)
        ).grid(row=row, column=0, sticky="w", padx=10, pady=6)
        var = tk.StringVar(value=self._get_value(key))
        self._vars[key] = var
        row_frame = tk.Frame(frame, bg=frame.cget("bg"))
        row_frame.grid(row=row, column=1, sticky="ew", padx=10, pady=8)
        row_frame.columnconfigure(0, weight=1)
        entry = RoundedEntry(row_frame, textvariable=var, width_chars=width)
        entry.grid(row=0, column=0, sticky="ew")
        self._entries[key] = entry.entry
        self._bind_clipboard(entry.entry)
        browse_btn = RoundedButton(
            row_frame,
            text="ОБЗОР",
            command=browse_cmd,
            width=92,
            height=30,
            radius=10,
            bg_color="#059669",
            hover_color="#047857",
            font=("Segoe UI", 9, "bold"),
        )
        browse_btn.grid(row=0, column=1, padx=(8, 0))
        self._rounded_buttons.append(browse_btn)

    def _get_value(self, key: str) -> str:
        return str(getattr(self._config, key, ""))

    def _entry_value(self, key: str) -> str:
        entry = self._entries.get(key)
        if entry is not None:
            return entry.get().strip()
        var = self._vars.get(key)
        return var.get().strip() if var is not None else ""

    @staticmethod
    def _bind_clipboard(entry: ttk.Entry) -> None:
        def _copy(_=None):
            entry.event_generate("<<Copy>>")
            return "break"

        def _cut(_=None):
            entry.event_generate("<<Cut>>")
            return "break"

        def _paste(_=None):
            entry.event_generate("<<Paste>>")
            return "break"

        def _menu(event):
            menu = tk.Menu(entry, tearoff=0)
            menu.add_command(label="Копировать", command=lambda: entry.event_generate("<<Copy>>"))
            menu.add_command(label="Вырезать", command=lambda: entry.event_generate("<<Cut>>"))
            menu.add_command(label="Вставить", command=lambda: entry.event_generate("<<Paste>>"))
            menu.tk_popup(event.x_root, event.y_root)

        entry.bind("<Control-c>", _copy)
        entry.bind("<Control-C>", _copy)
        entry.bind("<Control-x>", _cut)
        entry.bind("<Control-X>", _cut)
        entry.bind("<Control-v>", _paste)
        entry.bind("<Control-V>", _paste)
        entry.bind("<Control-Insert>", _copy)
        entry.bind("<Shift-Delete>", _cut)
        entry.bind("<Shift-Insert>", _paste)
        entry.bind("<Button-3>", _menu)

    def _choose_output_dir(self) -> None:
        selected = filedialog.askdirectory(
            title="Выберите папку для выгрузки откликов",
            initialdir=self._vars["output_dir"].get().strip() or None,
        )
        if selected:
            self._vars["output_dir"].set(selected)


    def _save(self) -> None:
        try:

            if self._entries:
                sample = next(iter(self._entries.values()))
                sample.update_idletasks()

            employer_id = self._entry_value("employer_id")
            hh_token = self._entry_value("hh_token")
            client_id = self._entry_value("client_id")
            client_secret = self._entry_value("client_secret")
            redirect_uri = self._entry_value("redirect_uri")
            app_name = self._entry_value("app_name") or "HR_Parcer"
            output_dir = self._entry_value("output_dir")
            scan_time = self._entry_value("scan_time") or "14:00"
            repeat_interval_raw = self._entry_value("repeat_interval_minutes")

            print(
                "[SETTINGS_UI] Raw form values: "
                f"employer_id={employer_id!r}, scan_time={scan_time!r}, "
                f"repeat_interval_minutes={repeat_interval_raw!r}, output_dir={output_dir!r}"
            )

            self._validate_scan_time(scan_time)
            repeat_interval_minutes = self._validate_repeat_interval(repeat_interval_raw)
            if not output_dir:
                raise ValueError("Путь выгрузки откликов не может быть пустым")

            selected_cities = [k for k, v in self._city_vars.items() if v.get()]
            selected_work_formats = [k for k, v in self._work_format_vars.items() if v.get()]
            selected_employment_types = [k for k, v in self._employment_vars.items() if v.get()]
            print(
                "[SETTINGS_UI] Filter vars at save: "
                f"cities={{{', '.join(f'{k}:{bool(v.get())}' for k, v in self._city_vars.items())}}}; "
                f"work_formats={{{', '.join(f'{k}:{bool(v.get())}' for k, v in self._work_format_vars.items())}}}; "
                f"employment_types={{{', '.join(f'{k}:{bool(v.get())}' for k, v in self._employment_vars.items())}}}"
            )
            print(
                "[SETTINGS_UI] Filter selection at save: "
                f"selected_cities={selected_cities!r}, "
                f"selected_work_formats={selected_work_formats!r}, "
                f"selected_employment_types={selected_employment_types!r}, "
                f"download_viewed={bool(self._download_viewed_var.get())}"
            )

            from dataclasses import replace

            updated = replace(
                self._config,
                employer_id=employer_id,
                hh_token=hh_token,
                scan_time=scan_time,
                repeat_interval_minutes=repeat_interval_minutes,
                client_id=client_id,
                client_secret=client_secret,
                redirect_uri=redirect_uri,
                app_name=app_name,
                output_dir=output_dir,
                debug_mode=bool(self._debug_var.get()),
                filters=FilterConfig(
                    cities=selected_cities,
                    work_formats=selected_work_formats,
                    employment_types=selected_employment_types,
                    download_viewed_vacancies=bool(self._download_viewed_var.get()),
                ),
            )
            self._on_save(updated)
            self._config = updated
            messagebox.showinfo("Готово", "Настройки сохранены и применены!")
        except ValueError as e:
            messagebox.showerror("Ошибка валидации", str(e))
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    @staticmethod
    def _validate_scan_time(value: str) -> None:
        import re

        if not re.fullmatch(r"\d{1,2}:\d{2}", value):
            raise ValueError(f"Неверный формат времени: «{value}». Ожидается HH:MM")
        h, m = map(int, value.split(":"))
        if not (0 <= h <= 23 and 0 <= m <= 59):
            raise ValueError(f"Недопустимое время: {value}")

    @staticmethod
    def _validate_repeat_interval(value: str) -> int:
        if value == "":
            return 0
        try:
            minutes = int(value)
        except ValueError:
            raise ValueError("Интервал повторного сканирования должен быть целым числом минут")
        if minutes < 0:
            raise ValueError("Интервал повторного сканирования не может быть отрицательным")
        return minutes

    def _reload(self) -> None:
        for key, var in self._vars.items():
            var.set(self._get_value(key))
        self._debug_var.set(bool(self._config.debug_mode))
        for option, var in self._city_vars.items():
            var.set(option in self._config.filters.cities)
        for option, var in self._work_format_vars.items():
            var.set(option in self._config.filters.work_formats)
        for option, var in self._employment_vars.items():
            var.set(option in self._config.filters.employment_types)
        self._download_viewed_var.set(bool(self._config.filters.download_viewed_vacancies))

    def refresh(self, config: Config) -> None:
        """Обновляет отображаемые значения при изменении конфига извне."""
        self._config = config
        self._reload()
