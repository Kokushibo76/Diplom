from __future__ import annotations

import tkinter as tk
import webbrowser
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Callable
from urllib.parse import parse_qs, quote, urlparse

from app.config import Config
from app.hh_client import HHApiError, HHClient
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry


class TokenTab:
    

    def __init__(
        self,
        parent: tk.Widget,
        config: Config,
        on_token_received: Callable[[str, str], None],
    ):
        self._config = config
        self._on_token_received = on_token_received
        self._tokens: dict = {}
        self._normalizing_code = False
        self._build(parent)

    def _build(self, parent: tk.Widget) -> None:
        ttk.Label(
            parent,
            text="Генерация токена HH.ru",
            font=("Segoe UI", 16, "bold"),
            foreground="#059669",
        ).pack(pady=12)

        ttk.Label(
            parent,
            text="Инструкция",
            font=("Segoe UI", 10, "bold"),
            foreground="#059669",
        ).pack(anchor=tk.W, padx=20, pady=(0, 6))
        instr = ttk.Frame(parent)
        instr.pack(fill=tk.X, padx=20, pady=6)
        steps = [
            "1. Нажмите кнопку ниже — откроется браузер.",
            "2. Авторизуйтесь на HH.ru.",
            "3. Скопируйте URL из адресной строки.",
            "4. Вставьте URL или только код в поле ниже.",
            "5. Нажмите «Получить токен».",
        ]
        for step in steps:
            ttk.Label(instr, text=step, font=("Segoe UI", 9)).pack(anchor=tk.W, pady=1)

        self._open_btn = RoundedButton(
            parent,
            text="ОТКРЫТЬ БРАУЗЕР ДЛЯ АВТОРИЗАЦИИ",
            command=self._open_browser,
            width=360,
            height=38,
            radius=12,
            bg_color="#059669",
            hover_color="#047857",
            font=("Segoe UI", 9, "bold"),
        )
        self._open_btn.pack(pady=10)

        ttk.Label(
            parent,
            text="Код авторизации",
            font=("Segoe UI", 10, "bold"),
            foreground="#059669",
        ).pack(anchor=tk.W, padx=20, pady=(2, 6))
        code_frame = ttk.Frame(parent)
        code_frame.pack(fill=tk.X, padx=20, pady=6)
        ttk.Label(
            code_frame,
            text="Вставьте URL из браузера или только код:",
            font=("Segoe UI", 9),
            foreground="#8fada2",
        ).pack(anchor=tk.W)

        self._code_var = tk.StringVar()
        self._code_var.trace_add("write", self._on_code_change)
        code_input = RoundedEntry(code_frame, textvariable=self._code_var, width_chars=64)
        code_input.pack(fill=tk.X, pady=6)
        self._code_entry = code_input.entry
        self._code_entry.bind("<Control-v>", lambda _e: self._paste_code())
        self._code_entry.bind("<Control-V>", lambda _e: self._paste_code())
        self._code_entry.bind("<Shift-Insert>", lambda _e: self._paste_code())
        self._code_entry.bind("<Button-3>", self._code_menu)

        btn_row = ttk.Frame(parent)
        btn_row.pack(pady=8)
        self._get_btn = RoundedButton(
            btn_row,
            text="ПОЛУЧИТЬ ТОКЕН",
            command=self._get_tokens,
            width=190,
            height=38,
            radius=12,
            bg_color="#059669",
            hover_color="#047857",
        )
        self._get_btn.pack(side=tk.LEFT, padx=8)
        self._get_btn.set_state(tk.DISABLED)

        self._clear_btn = RoundedButton(
            btn_row,
            text="ОЧИСТИТЬ",
            command=self._clear,
            width=160,
            height=38,
            radius=12,
            bg_color="#059669",
            hover_color="#047857",
        )
        self._clear_btn.pack(side=tk.LEFT, padx=8)

        ttk.Label(
            parent,
            text="Результат",
            font=("Segoe UI", 10, "bold"),
            foreground="#059669",
        ).pack(anchor=tk.W, padx=20, pady=(2, 6))
        result_frame = ttk.Frame(parent)
        result_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=8)
        self._result = tk.Text(
            result_frame,
            font=("Consolas", 9),
            state=tk.DISABLED,
            wrap=tk.WORD,
            bg="#f8fafb",
            fg="#1a2e25",
        )
        self._result.pack(fill=tk.BOTH, expand=True)

        self._copy_btn = RoundedButton(
            parent,
            text="СКОПИРОВАТЬ ACCESS TOKEN",
            command=self._copy_token,
            width=280,
            height=38,
            radius=12,
            bg_color="#059669",
            hover_color="#047857",
        )
        self._copy_btn.pack(pady=(0, 12))
        self._copy_btn.set_state(tk.DISABLED)

    def refresh(self, config: Config) -> None:
        self._config = config

    def update_token_display(self, token: str) -> None:
        
        if not token:
            return
        self._tokens["access_token"] = token
        self._copy_btn.set_state(tk.NORMAL)
        self._show_text(
            "Токен обновлён автоматически\n\n"
            f"Access Token:\n{token}\n\n"
            f"Обновлён: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}"
        )

    def _open_browser(self) -> None:
        if not self._config.client_id:
            messagebox.showerror("Отсутствует client_id", "client_id не задан.")
            return
        auth_url = (
            "https://hh.ru/oauth/authorize"
            f"?response_type=code"
            f"&client_id={self._config.client_id}"
            f"&redirect_uri={quote(self._config.redirect_uri)}"
        )
        webbrowser.open(auth_url)

    def _code_menu(self, event) -> None:
        menu = tk.Menu(self._code_entry, tearoff=0)
        menu.add_command(label="Копировать", command=lambda: self._code_entry.event_generate("<<Copy>>"))
        menu.add_command(label="Вырезать", command=lambda: self._code_entry.event_generate("<<Cut>>"))
        menu.add_command(label="Вставить", command=self._paste_code)
        menu.add_command(label="Удалить", command=lambda: self._code_var.set(""))
        menu.tk_popup(event.x_root, event.y_root)

    def _paste_code(self, _event=None) -> str:
        try:
            try:
                raw = self._code_entry.clipboard_get()
            except Exception:
                raw = self._code_entry.winfo_toplevel().clipboard_get()
            text = (raw or "").strip()
            parsed_code = self._extract_code(text)
            value = parsed_code if parsed_code else text
            self._code_var.set(value)
            self._code_entry.icursor(tk.END)
            print(f"[TOKEN_UI] Paste detected: raw_len={len(text)}, parsed_code_len={len(parsed_code or '')}")
        except Exception as e:
            print(f"[TOKEN_UI] Paste error: {e}")
        return "break"

    def _extract_code(self, value: str) -> str:
        if not value:
            return ""
        if "://" in value or "?" in value or "#" in value:
            try:
                parsed = urlparse(value)
                query = parse_qs(parsed.query or "")
                fragment = parse_qs(parsed.fragment or "")
                for key in ("code", "CODE"):
                    if query.get(key):
                        return (query[key][0] or "").strip()
                    if fragment.get(key):
                        return (fragment[key][0] or "").strip()
            except Exception:
                pass

        lower = value.lower()
        marker = "code="
        if marker in lower:
            idx = lower.index(marker) + len(marker)
            tail = value[idx:]
            for stop in ("&", "#", " ", "\n", "\r", "\t"):
                if stop in tail:
                    tail = tail.split(stop, 1)[0]
            return tail.strip()
        return ""

    def _on_code_change(self, *_) -> None:
        code = self._code_var.get().strip()
        if not self._normalizing_code:
            parsed_code = self._extract_code(code)
            if parsed_code and parsed_code != code:
                self._normalizing_code = True
                self._code_var.set(parsed_code)
                self._normalizing_code = False
                code = parsed_code

        state = tk.NORMAL if len(code) > 10 else tk.DISABLED
        self._get_btn.set_state(state)

    def _get_tokens(self) -> None:
        code = self._code_var.get().strip()
        if not code:
            messagebox.showerror("Ошибка", "Введите код авторизации")
            return

        self._get_btn.set_state(tk.DISABLED)
        try:
            data = HHClient.exchange_code(
                code=code,
                client_id=self._config.client_id,
                client_secret=self._config.client_secret,
                redirect_uri=self._config.redirect_uri,
                debug_mode=self._config.debug_mode,
            )
            self._tokens = {
                "access_token": data.get("access_token", ""),
                "refresh_token": data.get("refresh_token", ""),
                "expires_in": data.get("expires_in", 0),
            }
            self._show_result(data)
            self._copy_btn.set_state(tk.NORMAL)
            self._on_token_received(data["access_token"], data.get("refresh_token", ""))
            messagebox.showinfo("Успех", "Токен получен и применён!")
        except HHApiError as e:
            self._show_text(f"ОШИБКА:\n{e}")
            messagebox.showerror("Ошибка HH.ru", str(e))
        except Exception as e:
            self._show_text(f"ОШИБКА:\n{e}")
            messagebox.showerror("Ошибка соединения", str(e))
        finally:
            self._on_code_change()

    def _show_result(self, data: dict) -> None:
        access = data.get("access_token", "")
        refresh = data.get("refresh_token", "")
        expires = data.get("expires_in", 0)
        lines = [
            "Токены готовы\n",
            f"Access Token:\n{access}\n",
        ]
        if refresh:
            lines.append(f"\nRefresh Token:\n{refresh}\n")
        lines.append(f"\nДействителен: {expires // 3600} часов ({expires} сек)")
        lines.append(f"\nПолучен: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        self._show_text("".join(lines))

    def _show_text(self, text: str) -> None:
        self._result.config(state=tk.NORMAL)
        self._result.delete("1.0", tk.END)
        self._result.insert(tk.END, text)
        self._result.config(state=tk.DISABLED)

    def _copy_token(self) -> None:
        token = self._tokens.get("access_token", "")
        if token:
            self._copy_btn.clipboard_clear()
            self._copy_btn.clipboard_append(token)
            messagebox.showinfo("Скопировано", "Access Token скопирован!")

    def _clear(self) -> None:
        self._code_var.set("")
        self._tokens = {}
        self._show_text("")
        self._get_btn.set_state(tk.DISABLED)
        self._copy_btn.set_state(tk.DISABLED)
