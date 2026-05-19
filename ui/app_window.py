from __future__ import annotations

import math
import logging
import shutil
import sys
import threading
import ctypes
import zipfile
from ctypes import wintypes
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from time import perf_counter

import tkinter as tk
from tkinter import ttk

from app.config import Config
from app.filters import candidate_passes, extract_candidate
from app.hh_client import HHClient, HHApiError, TokenExpiredError
from app.scheduler import Scheduler
from app.smtp_client import SmtpClient
from app.db_client import DBClient
from ui.styles import apply as apply_styles
from ui.rounded_button import RoundedButton
from ui.tab_parser import ParserTab
from ui.tab_settings import SettingsTab
from ui.tab_token_modern import TokenTabModern as TokenTab
from ui.tab_profile import ProfileTab

logger = logging.getLogger(__name__)
BORDER_GRAY = "#e2e8e6"
ACCENT_PRIMARY = "#4f46e5"


if getattr(sys, "frozen", False):
    _BASE_DIR = Path(sys.executable).parent
else:
    _BASE_DIR = Path(__file__).resolve().parent.parent

_CONFIG_PATH = _BASE_DIR / "config.json"
_EXAMPLE_PATH = _BASE_DIR / "config.example.json"


def _load_config() -> Config:
    from dataclasses import fields as dc_fields

    cfg = Config.load(_EXAMPLE_PATH) if _EXAMPLE_PATH.exists() else Config()

    old_path = Path.home() / "Desktop" / "Resume" / "config.json"
    if old_path.exists() and old_path != _CONFIG_PATH:
        old_cfg = Config.load(old_path)
        cfg.filters = old_cfg.filters
        for f in dc_fields(cfg):
            if f.name == "filters":
                continue
            if getattr(old_cfg, f.name):
                setattr(cfg, f.name, getattr(old_cfg, f.name))

    if _CONFIG_PATH.exists():
        actual = Config.load(_CONFIG_PATH)
        cfg.filters = actual.filters
        for f in dc_fields(cfg):
            if f.name == "filters":
                continue
            if getattr(actual, f.name):
                setattr(cfg, f.name, getattr(actual, f.name))

    cfg.save(_CONFIG_PATH)
    return cfg


class AppWindow:
    FULL_WIDTH = 850
    FULL_HEIGHT = 750
    COMPACT_WIDTH = 258
    COMPACT_HEIGHT = 182

    def __init__(self, root: tk.Tk, user: User = None, config: Config = None, logout_callback=None):
        self.root = root
        self.user = user
        self.config = config or _load_config()
        self.logout_callback = logout_callback
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._drag_enabled = False
        self._set_windows_app_id()
        root.withdraw()
        root.overrideredirect(True)
        root.title("HH.ru Парсер кандидатов")
        root.geometry(f"{self.FULL_WIDTH}x{self.FULL_HEIGHT}")
        root.configure(bg="white")
        root.bind("<Escape>", lambda _e: self._close_window())
        root.protocol("WM_DELETE_WINDOW", self._close_window)

        self.CONFIG_PATH = _CONFIG_PATH

        self.RESUME_DIR = Path(self.config.output_dir).expanduser()
        self._next_run_at: datetime | None = None
        self._wait_countdown_seq = 0
        self._is_compact_mode = False

        self.RESUME_DIR.mkdir(parents=True, exist_ok=True)
        self._setup_logging()

        apply_styles(ttk.Style())
        self._build_ui()
        self._bind_window_drag()
        self._is_compact_mode = False
        self._place_bottom_right()
        self._apply_rounded_corners(24)
        self._show_in_taskbar(show=True)

        self.db_client = DBClient(self.config.db)
        if self.db_client.connect():
            self._log("Подключено к базе данных hr_department")
        else:
            self._log("Не удалось подключиться к базе данных hr_department", "ERROR")

        self.scheduler = Scheduler(
            scan_time=self.config.scan_time,
            callback=self._run_cycle,
            repeat_interval_minutes=self.config.repeat_interval_minutes,
        )

        root.after(500, self._auto_start)
        root.after(700, lambda: self._apply_rounded_corners(24))
        root.after(750, self._raise_overlays)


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
        self._close_btn.place(relx=1.0, x=-26, y=16, anchor="ne")
        self._close_btn.bind("<Button-1>", lambda _e: self._close_window())
        self._close_btn.bind("<Configure>", lambda _e: self._draw_close_button())
        self._draw_close_button()

        self._main_container = ttk.Frame(self.root)
        container = self._main_container
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 50))

        tabs_row = ttk.Frame(container)
        tabs_row.pack(fill=tk.X, pady=(0, 14))
        tabs_inner = ttk.Frame(tabs_row)
        tabs_inner.pack(anchor="center", pady=(1, 2))

        content = ttk.Frame(container)
        content.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        parser_frame = ttk.Frame(content)
        settings_frame = ttk.Frame(content)
        token_frame = ttk.Frame(content)
        profile_frame = ttk.Frame(content)

        self._tab_frames = {
            "parser": parser_frame,
            "settings": settings_frame,
            "token": token_frame,
            "profile": profile_frame,
        }

        self._tab_buttons: dict[str, RoundedButton] = {}
        self._tab_buttons["parser"] = RoundedButton(
            tabs_inner,
            text="ПАРСЕР",
            command=lambda: self._switch_tab("parser"),
            width=170,
            height=36,
            radius=12,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["parser"].pack(side=tk.LEFT, padx=5)

        self._tab_buttons["settings"] = RoundedButton(
            tabs_inner,
            text="НАСТРОЙКИ",
            command=lambda: self._switch_tab("settings"),
            width=170,
            height=36,
            radius=12,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["settings"].pack(side=tk.LEFT, padx=5)

        self._tab_buttons["token"] = RoundedButton(
            tabs_inner,
            text="ГЕНЕРАЦИЯ ТОКЕНА",
            command=lambda: self._switch_tab("token"),
            width=210,
            height=36,
            radius=12,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["token"].pack(side=tk.LEFT, padx=5)

        self._tab_buttons["profile"] = RoundedButton(
            tabs_inner,
            text="ПРОФИЛЬ",
            command=lambda: self._switch_tab("profile"),
            width=170,
            height=36,
            radius=12,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["profile"].pack(side=tk.LEFT, padx=5)

        self.parser_tab = ParserTab(
            parser_frame,
            resume_dir=str(self.RESUME_DIR),
            on_start=self._start,
            on_stop=self._stop,
        )
        self.settings_tab = SettingsTab(
            settings_frame,
            config=self.config,
            on_save=self._on_settings_saved,
        )
        self.token_tab = TokenTab(
            token_frame,
            config=self.config,
            on_token_received=self._on_token_received,
        )
        self.profile_tab = ProfileTab(
            profile_frame,
            user=self.user,
            logout_callback=self.logout,
            db_client=self.db_client,
        )

        self._switch_tab("parser")

        self._compact_container = ttk.Frame(self.root)
        compact_body = ttk.Frame(self._compact_container)
        compact_body.pack(fill=tk.BOTH, expand=True, pady=(0, 0))
        compact_buttons = ttk.Frame(compact_body)
        compact_buttons.pack(expand=True)

        RoundedButton(
            compact_buttons,
            text="ПАРСЕР",
            command=lambda: self._open_from_compact("parser"),
            width=220,
            height=36,
            radius=11,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(pady=2)
        RoundedButton(
            compact_buttons,
            text="НАСТРОЙКИ",
            command=lambda: self._open_from_compact("settings"),
            width=220,
            height=36,
            radius=11,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(pady=2)
        RoundedButton(
            compact_buttons,
            text="ГЕНЕРАЦИЯ ТОКЕНА",
            command=lambda: self._open_from_compact("token"),
            width=220,
            height=36,
            radius=11,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(pady=2)
        RoundedButton(
            compact_buttons,
            text="ПРОФИЛЬ",
            command=lambda: self._open_from_compact("profile"),
            width=220,
            height=36,
            radius=11,
            border_color=BORDER_GRAY,
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(pady=2)

        self._minimize_handle = tk.Canvas(
            self.root,
            height=25,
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

    def _close_window(self) -> None:
        try:
            if hasattr(self, 'scheduler'):
                self.scheduler.stop()
            if hasattr(self, 'db_client'):
                self.db_client.disconnect()
        except Exception as e:
            print(f"Error during shutdown: {e}")
        finally:
            self.root.destroy()

    def logout(self) -> None:
        self.root.destroy()
        if self.logout_callback:
            self.logout_callback()

    def _raise_overlays(self) -> None:
        try:
            self._close_btn.place_configure(relx=1.0, x=-5, y=4, anchor="ne")
            self._minimize_handle.place_configure(relx=0.0, rely=1.0, relwidth=1.0, anchor="sw")
            tk.Misc.lift(self._close_btn)
            tk.Misc.lift(self._minimize_handle)
        except Exception:
            pass

    def _switch_tab(self, tab_key: str) -> None:
        for key, frame in self._tab_frames.items():
            if key == tab_key:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()
        for key, button in self._tab_buttons.items():
            if key == tab_key:
                button.set_state(tk.DISABLED)
                button.set_palette(
                    disabled_color=ACCENT_PRIMARY,
                    disabled_border_color=BORDER_GRAY,
                    text_color="#ffffff",
                )
            else:
                button.set_state(tk.NORMAL)
                button.set_palette(
                    border_color=BORDER_GRAY,
                )

    def _draw_round_rect(self, c: tk.Canvas, x1, y1, x2, y2, r, color):
        r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1
        ]
        c.create_polygon(points, fill=color, outline=color, smooth=True, splinesteps=36)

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

    def _open_from_compact(self, tab_key: str) -> None:
        self._enter_full_mode(tab_key)

    def _enter_compact_mode(self) -> None:
        self._is_compact_mode = True
        self._main_container.pack_forget()
        self._compact_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=(2, 1))
        self._place_bottom_right()
        self._apply_rounded_corners(24)
        self._raise_overlays()

    def _enter_full_mode(self, tab_key: str) -> None:
        self._is_compact_mode = False
        self._compact_container.pack_forget()
        self._main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 8))
        self._switch_tab(tab_key)
        self._place_bottom_right()
        self._apply_rounded_corners(24)
        self._raise_overlays()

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

    def _place_bottom_right(self) -> None:
        self.root.update_idletasks()
        if self._is_compact_mode:
            width, height = self.COMPACT_WIDTH, self.COMPACT_HEIGHT
        else:
            width, height = self.FULL_WIDTH, self.FULL_HEIGHT
        left, top, right, bottom = self._get_work_area()
        margin_x = 12
        margin_y = 12
        x = max(left, right - width - margin_x)
        y = max(top, bottom - height - margin_y)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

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
                "HHruRedux.Parser"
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


    def _auto_start(self) -> None:
        self._start()
        self.parser_tab.status_label.config(text="Работает (авто)")

    def _start(self) -> None:
        self.scheduler.start()
        self.parser_tab.set_running(True)
        self._ui_set_wait_countdown("расчет...")
        self._log("Парсер запущен")

    def _stop(self) -> None:
        self.scheduler.stop()
        self._next_run_at = None
        self._ui_set_wait_countdown("--:--:--")
        self.parser_tab.set_running(False)
        self._log("Парсер остановлен")


    def _run_cycle(self) -> None:
        cycle_started = perf_counter()
        self._ui_reset_progress()
        self._ui_set_phase("Получение вакансий")
        self._log("Начало цикла сбора откликов...")
        client = HHClient(
            self.config.hh_token,
            self.config.employer_id,
            self.config.app_name,
            debug_mode=self.config.debug_mode,
        )

        try:
            vacancies = client.get_vacancies()
        except TokenExpiredError:
            if self._try_refresh(client):
                vacancies = client.get_vacancies()
            else:
                self._log("Токен истёк. Обновите токен во вкладке «Генерация токена».", "ERROR")
                self._start_wait_countdown()
                return
        except HHApiError as e:
            self._log(f"Ошибка API при получении вакансий: {e}", "ERROR")
            self._ui_set_phase("Ошибка при получении вакансий")
            self._start_wait_countdown()
            return

        self._log(f"Найдено активных вакансий: {len(vacancies)}")
        self._ui_set_vacancy_progress(0, len(vacancies))
        self._ui_set_phase("Обработка вакансий и откликов")

        cycle_resume_paths: dict[str, Path] = {}
        new_pdfs: list[Path] = []
        cycle_lock = threading.Lock()
        pdfs_lock = threading.Lock()
        stat_lock = threading.Lock()
        stats = {
            "vacancies_done": 0,
            "responses_expected": 0,
            "responses_total": 0,
            "responses_processed": 0,
            "targets_total": 0,
            "targets_done": 0,
            "downloaded": 0,
            "output_files": 0,
            "duplicates": 0,
            "filtered": 0,
            "download_errors": 0,
            "db_saved": 0,
        }

        def update_resume_progress() -> None:
            with stat_lock:
                done = stats["responses_processed"]
                total = stats["responses_expected"]
                output_files = stats["output_files"]
            self._ui_set_resume_progress(done, total, output_files)

        def process_vacancy(vacancy: dict) -> None:
            if self.scheduler.stop_requested:
                return
            v_id, v_name = vacancy["id"], vacancy["name"]
            self._log(f"Вакансия: {v_name}")

            v_client = HHClient(
                self.config.hh_token,
                self.config.employer_id,
                self.config.app_name,
                debug_mode=self.config.debug_mode,
            )
            try:
                items, response_ids, found_total = v_client.get_responses(v_id)
                with stat_lock:
                    stats["responses_expected"] += found_total
                    stats["responses_total"] += len(items)
                update_resume_progress()
            except TokenExpiredError:
                if self._try_refresh(v_client):
                    items, response_ids, found_total = v_client.get_responses(v_id)
                    with stat_lock:
                        stats["responses_expected"] += found_total
                        stats["responses_total"] += len(items)
                    update_resume_progress()
                else:
                    self._log("Токен истёк — прерываю обработку вакансий", "ERROR")
                    return
            except HHApiError as e:
                self._log(f"  Ошибка откликов [{v_name}]: {e}", "ERROR")
                return

            def is_unread(item: dict) -> bool:
                return item.get("has_updates") is True

            response_ids = [
                str(item.get("id"))
                for item in items
                if item.get("id") and is_unread(item)
            ]

            unread_items = [item for item in items if is_unread(item)]
            process_viewed = bool(self.config.filters.download_viewed_vacancies)
            selected_items = items if process_viewed else unread_items

            try:
                v_client.view_responses(items)
                v_client.mark_read(response_ids)
            except TokenExpiredError:
                if self._try_refresh(v_client):
                    v_client.view_responses(items)
                    v_client.mark_read(response_ids)
                else:
                    self._log("Токен истёк — прерываю обработку вакансий", "ERROR")
                    return
            except HHApiError as e:
                self._log(f"  Ошибка отметки read [{v_name}]: {e}", "WARNING")

            def process_item(item: dict) -> None:
                if self.scheduler.stop_requested:
                    return

                with stat_lock:
                    stats["responses_processed"] += 1

                resume = item.get("resume", {})
                if not candidate_passes(resume, self.config.filters):
                    with stat_lock:
                        stats["filtered"] += 1
                    if stats["responses_processed"] % 10 == 0:
                        update_resume_progress()
                    return

                try:
                    saved = self.db_client.add_candidate_from_resume(item, resume)
                    if saved:
                        with stat_lock:
                            stats["db_saved"] += 1
                    else:
                        self._log(f"  Не удалось сохранить кандидата в БД (возможно, уже существует)", "WARNING")
                except Exception as e:
                    self._log(f"  Ошибка сохранения кандидата в БД: {e}", "WARNING")

                candidate = extract_candidate(resume, v_id, v_name)
                resume_id = str(candidate.get("resume_id") or "")

                with stat_lock:
                    stats["targets_total"] += 1

                with cycle_lock:
                    is_duplicate_resume = (
                        bool(resume_id)
                        and (resume_id in cycle_resume_paths)
                    )

                    if is_duplicate_resume:
                        source_pdf = cycle_resume_paths.get(resume_id)
                    else:
                        source_pdf = None

                if is_duplicate_resume:
                    copied_path = self._copy_pdf_for_vacancy(candidate, source_pdf)
                    if copied_path:
                        with pdfs_lock:
                            new_pdfs.append(copied_path)
                        with stat_lock:
                            stats["output_files"] += 1
                        with stat_lock:
                            stats["duplicates"] += 1
                            stats["targets_done"] += 1
                    update_resume_progress()
                    return

                pdf_path = self._download_pdf(v_client, candidate)
                if pdf_path:
                    with cycle_lock:
                        if resume_id:
                            cycle_resume_paths[resume_id] = pdf_path
                    with pdfs_lock:
                        new_pdfs.append(pdf_path)
                    with stat_lock:
                        stats["downloaded"] += 1
                        stats["output_files"] += 1
                        stats["targets_done"] += 1
                        downloaded_now = stats["downloaded"]
                        total_now = stats["targets_total"]
                    if downloaded_now % 10 == 0:
                        self._log(f"Прогресс скачивания: {downloaded_now}/{total_now}")
                else:
                    with stat_lock:
                        stats["download_errors"] += 1
                        stats["targets_done"] += 1
                update_resume_progress()

            with ThreadPoolExecutor(max_workers=8) as item_pool:
                item_futures = [item_pool.submit(process_item, item) for item in selected_items]
                for future in as_completed(item_futures):
                    if self.scheduler.stop_requested:
                        break
                    try:
                        future.result()
                    except TokenExpiredError:
                        self._log(f"  Токен истёк при обработке отклика [{v_name}]", "WARNING")
                    except HHApiError as e:
                        self._log(f"  Ошибка API при обработке отклика [{v_name}]: {e}", "WARNING")
                    except Exception as e:
                        self._log(f"  Ошибка обработки отклика [{v_name}]: {e}", "WARNING")

            with stat_lock:
                stats["vacancies_done"] += 1
                vacancies_done = stats["vacancies_done"]
            self._ui_set_vacancy_progress(vacancies_done, len(vacancies))

        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = {pool.submit(process_vacancy, v): v for v in vacancies}
            for future in as_completed(futures):
                if self.scheduler.stop_requested:
                    break
                try:
                    future.result()
                except Exception as e:
                    v_name = futures[future].get("name", "?")
                    self._log(f"Ошибка в потоке [{v_name}]: {e}", "ERROR")

        if new_pdfs:
            self._archive_and_cleanup(new_pdfs)

        self._ui_set_phase("Финализация цикла")
        if new_pdfs:
            self._log(f"Новых резюме: {len(new_pdfs)}")
        else:
            self._log("Новых подходящих кандидатов нет")

        elapsed = perf_counter() - cycle_started
        with stat_lock:
            summary = (
                f"Цикл завершён за {elapsed:.1f} с · "
                f"вакансий: {len(vacancies)}, откликов: {stats['responses_total']}, "
                f"к обработке: {stats['targets_total']}, файлов в архив: {stats['output_files']}, "
                f"сохранено в БД: {stats['db_saved']}, "
                f"отфильтровано: {stats['filtered']}, ошибок скачивания: {stats['download_errors']}"
            )
        self._ui_set_phase("Цикл завершён")
        self._log(summary)
        self._start_wait_countdown()

    def _download_pdf(self, client: HHClient, candidate: dict) -> Path | None:
        resume = candidate["resume_data"]
        safe_name = self._safe(candidate["ФИО"][:50])
        filename = f"{safe_name}_{candidate['resume_id']}.pdf"
        dest = self.RESUME_DIR / self._safe(candidate["vacancy_name"])
        try:
            path = client.download_pdf(
                resume, dest, filename,
                stop_check=lambda: self.scheduler.stop_requested,
            )
            return path
        except HHApiError as e:
            self._log(f"  Ошибка скачивания {candidate['ФИО']}: {e}", "ERROR")
            return None

    def _copy_pdf_for_vacancy(self, candidate: dict, source_pdf: Path | None) -> Path | None:
        if not source_pdf or not source_pdf.exists():
            return None
        safe_name = self._safe(candidate["ФИО"][:50])
        filename = f"{safe_name}_{candidate['resume_id']}.pdf"
        dest_dir = self.RESUME_DIR / self._safe(candidate["vacancy_name"])
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / filename
        if dest_path == source_pdf:
            return dest_path
        shutil.copy2(source_pdf, dest_path)
        return dest_path

    def _archive_and_cleanup(self, new_pdfs: list[Path]) -> None:
        archive_path = self.RESUME_DIR / "resumes.zip"
        vacancy_dirs: set[Path] = {
            p.parent for p in new_pdfs if p.parent != self.RESUME_DIR
        }

        self._ui_set_phase("Архивация резюме")
        self._log(f"Создаю архив: {archive_path.name}")
        try:
            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for pdf in new_pdfs:
                    if pdf.exists():
                        zf.write(pdf, pdf.relative_to(self.RESUME_DIR))
            self._log(f"Архив создан: {archive_path.name} ({len(new_pdfs)} файлов)")
        except Exception as e:
            self._log(f"Ошибка создания архива: {e}", "ERROR")
            return

        if self.config.smtp.enabled:
            self._ui_set_phase("Отправка email")
            self._log("Отправка email с архивом...")
            smtp_client = SmtpClient(self.config)
            if smtp_client.send_zip_email(archive_path):
                self._log("Email успешно отправлен!")
            else:
                self._log("Ошибка отправки email", "ERROR")

        self._ui_set_phase("Удаление папок вакансий")
        for d in vacancy_dirs:
            try:
                if d.exists():
                    shutil.rmtree(d)
            except Exception as e:
                self._log(f"Ошибка удаления папки {d.name}: {e}", "WARNING")
        self._log("Папки вакансий удалены")


    def _try_refresh(self, client: HHClient) -> bool:
        if not self.config.refresh_token:
            return False
        self._log("Обновляю access token...")
        try:
            data = HHClient.refresh_access_token(
                self.config.refresh_token,
                self.config.client_id,
                self.config.client_secret,
                debug_mode=self.config.debug_mode,
            )
            self.config.hh_token = data["access_token"]
            self.config.refresh_token = data.get("refresh_token", self.config.refresh_token)
            self.config.save(self.CONFIG_PATH)
            client.token = self.config.hh_token
            self._log("Токен обновлён")
            return True
        except HHApiError as e:
            self._log(f"Не удалось обновить токен: {e}", "ERROR")
            return False


    def _on_settings_saved(self, cfg: Config) -> None:
        self.config = cfg
        self.config.save(self.CONFIG_PATH)
        self.scheduler.scan_time = cfg.scan_time
        self.scheduler.repeat_interval_minutes = cfg.repeat_interval_minutes
        self.RESUME_DIR = Path(cfg.output_dir).expanduser()
        self.RESUME_DIR.mkdir(parents=True, exist_ok=True)
        self.parser_tab.set_resume_dir(str(self.RESUME_DIR))
        self.token_tab.refresh(cfg)

        if hasattr(self, 'db_client'):
            self.db_client.disconnect()
        self.db_client = DBClient(cfg.db)
        if self.db_client.connect():
            self._log("Подключено к базе данных hr_department")
        else:
            self._log("Не удалось подключиться к базе данных hr_department", "ERROR")

        if self.scheduler.running:
            self._start_wait_countdown()
        self._log("Настройки сохранены")

    def _on_token_received(self, access: str, refresh: str) -> None:
        self.config.hh_token = access
        self.config.refresh_token = refresh
        self.config.save(self.CONFIG_PATH)
        self.settings_tab.refresh(self.config)
        self._log("Новый токен сохранён в config.json")


    def _log(self, message: str, level: str = "INFO") -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}"
        getattr(logger, level.lower(), logger.info)(message)

        def _update():
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.append_log(line)

        self.root.after_idle(_update)

    def _ui_set_phase(self, text: str) -> None:
        def _update() -> None:
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.set_phase(text)

        self.root.after_idle(_update)

    def _ui_reset_progress(self) -> None:
        def _update() -> None:
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.reset_progress()

        self.root.after_idle(_update)

    def _ui_set_vacancy_progress(self, done: int, total: int) -> None:
        def _update() -> None:
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.set_vacancy_progress(done, total)

        self.root.after_idle(_update)

    def _ui_set_resume_progress(
        self,
        done: int,
        total: int,
        downloaded: int,
    ) -> None:
        def _update() -> None:
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.set_resume_progress(done, total, downloaded)

        self.root.after_idle(_update)

    def _ui_set_wait_countdown(self, text: str) -> None:
        def _update() -> None:
            if hasattr(self, "parser_tab") and self.parser_tab.winfo_exists():
                self.parser_tab.set_wait_countdown(text)

        self.root.after_idle(_update)

    def _start_wait_countdown(self) -> None:
        self._wait_countdown_seq += 1
        if not self.scheduler.running:
            self._next_run_at = None
            self._ui_set_wait_countdown("--:--:--")
            return
        self._next_run_at = self._calc_next_run_at()
        self._tick_wait_countdown(self._wait_countdown_seq)

    def _tick_wait_countdown(self, seq: int) -> None:
        if seq != self._wait_countdown_seq:
            return

        try:
            if not hasattr(self, "root") or not self.root.winfo_exists():
                return
        except:
            return

        if not self.scheduler.running or self._next_run_at is None:
            self._ui_set_wait_countdown("--:--:--")
            return

        now = datetime.now()
        remaining = self._next_run_at - now
        total_seconds = max(0, int(remaining.total_seconds()))
        hours, rem = divmod(total_seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        self._ui_set_wait_countdown(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

        if total_seconds == 0:
            return
        self.root.after(1000, lambda: self._tick_wait_countdown(seq))

    def _calc_next_run_at(self) -> datetime:
        return self.scheduler.calc_next_run_at(datetime.now())

    def _setup_logging(self) -> None:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )

    @staticmethod
    def _safe(name: str) -> str:
        for ch in r'<>:"|?*\\/':
            name = name.replace(ch, "_")
        return name[:100].strip()

