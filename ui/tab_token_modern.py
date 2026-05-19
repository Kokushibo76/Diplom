from __future__ import annotations

import tkinter as tk
import webbrowser
from datetime import datetime
from tkinter import messagebox
from typing import Callable
from urllib.parse import parse_qs, quote, urlparse

import customtkinter as ctk

from app.config import Config
from app.hh_client import HHApiError, HHClient
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    SURFACE_BG,
    CARD_BG,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    BORDER_COLOR,
    BUTTON_HEIGHT,
    BUTTON_RADIUS,
    PAGE_PAD_X,
    PAGE_PAD_Y,
    SECTION_PAD_X,
    SECTION_PAD_Y,
)


class TokenTabModern:
    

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

        container = ctk.CTkFrame(parent, fg_color=SURFACE_BG, corner_radius=0)
        container.pack(fill=tk.BOTH, expand=True)


        shell = ctk.CTkFrame(container, fg_color="transparent")
        shell.pack(fill=tk.BOTH, expand=True, padx=PAGE_PAD_X, pady=PAGE_PAD_Y)


        title_label = ctk.CTkLabel(
            shell,
            text="Генерация токена HH.ru",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=ACCENT_PRIMARY_DARK,
        )
        title_label.pack(pady=(4, 18))


        main_content = ctk.CTkFrame(
            shell,
            fg_color=CARD_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER_COLOR
        )
        main_content.pack(fill=tk.BOTH, expand=True)


        self._build_instructions_section(main_content)


        self._build_auth_section(main_content)


        self._build_result_section(main_content)

    def _build_instructions_section(self, parent: ctk.CTkFrame) -> None:
        instructions_frame = ctk.CTkFrame(parent, fg_color="transparent")
        instructions_frame.pack(fill=tk.X, padx=SECTION_PAD_X, pady=SECTION_PAD_Y)


        ctk.CTkLabel(
            instructions_frame,
            text="Инструкция по получению токена",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor=tk.W, pady=(0, 12))


        steps_container = ctk.CTkFrame(
            instructions_frame,
            fg_color="#faf5ff",
            corner_radius=8,
            border_width=1,
            border_color=BORDER_COLOR
        )
        steps_container.pack(fill=tk.X, pady=(0, 16))

        steps = [
            ("1", "Нажмите кнопку ниже — откроется браузер для авторизации"),
            ("2", "Авторизуйтесь на HH.ru с вашими учетными данными"),
            ("3", "Разрешите доступ приложению"),
            ("4", "Скопируйте URL из адресной строки браузера"),
            ("5", "Вставьте URL или только код авторизации в поле ниже"),
            ("6", "Нажмите «Получить токен» для завершения"),
        ]

        for i, (step_num, step_text) in enumerate(steps):
            step_frame = ctk.CTkFrame(steps_container, fg_color="transparent")
            step_frame.pack(fill=tk.X, padx=16, pady=8)


            step_label = ctk.CTkLabel(
                step_frame,
                text=step_num,
                width=24,
                height=24,
                corner_radius=12,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=ACCENT_PRIMARY,
                text_color="#ffffff",
            )
            step_label.pack(side=tk.LEFT, padx=(0, 12))


            ctk.CTkLabel(
                step_frame,
                text=step_text,
                font=ctk.CTkFont(size=11),
                text_color=TEXT_PRIMARY,
                wraplength=600,
                justify=tk.LEFT,
            ).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _build_auth_section(self, parent: ctk.CTkFrame) -> None:
        auth_frame = ctk.CTkFrame(parent, fg_color="transparent")
        auth_frame.pack(fill=tk.X, padx=SECTION_PAD_X, pady=(0, SECTION_PAD_Y))


        self._open_btn = ctk.CTkButton(
            auth_frame,
            text="ОТКРЫТЬ БРАУЗЕР ДЛЯ АВТОРИЗАЦИИ",
            command=self._open_browser,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
        )
        self._open_btn.pack(fill=tk.X, pady=(0, 20))


        ctk.CTkLabel(
            auth_frame,
            text="Код авторизации",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor=tk.W, pady=(0, 8))

        ctk.CTkLabel(
            auth_frame,
            text="Вставьте URL из браузера или только код авторизации:",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_SECONDARY,
        ).pack(anchor=tk.W, pady=(0, 8))

        self._code_var = tk.StringVar()
        self._code_var.trace_add("write", self._on_code_change)

        self._code_entry = ctk.CTkEntry(
            auth_frame,
            textvariable=self._code_var,
            height=40,
            corner_radius=8,
            border_width=1,
            border_color=BORDER_COLOR,
            font=ctk.CTkFont(size=11),
            placeholder_text="https://hh.ru/?code=...",
        )
        self._code_entry.pack(fill=tk.X, pady=(0, 16))


        self._code_entry.bind("<Control-v>", lambda _e: self._paste_code())
        self._code_entry.bind("<Control-V>", lambda _e: self._paste_code())
        self._code_entry.bind("<Shift-Insert>", lambda _e: self._paste_code())


        buttons_frame = ctk.CTkFrame(auth_frame, fg_color="transparent")
        buttons_frame.pack(fill=tk.X, pady=(0, 12))

        self._get_btn = ctk.CTkButton(
            buttons_frame,
            text="ПОЛУЧИТЬ ТОКЕН",
            command=self._get_tokens,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            width=200,
        )
        self._get_btn.pack(side=tk.LEFT, padx=(0, 12))

        self._clear_btn = ctk.CTkButton(
            buttons_frame,
            text="ОЧИСТИТЬ",
            command=self._clear,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#6b7280",
            hover_color="#4b5563",
            width=160,
        )
        self._clear_btn.pack(side=tk.LEFT)


        self._get_btn.configure(state=tk.DISABLED)

    def _build_result_section(self, parent: ctk.CTkFrame) -> None:
        result_frame = ctk.CTkFrame(parent, fg_color="transparent")
        result_frame.pack(fill=tk.BOTH, expand=True, padx=SECTION_PAD_X, pady=(0, SECTION_PAD_Y))


        ctk.CTkLabel(
            result_frame,
            text="Результат",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor=tk.W, pady=(0, 8))


        self._result_textbox = ctk.CTkTextbox(
            result_frame,
            height=200,
            corner_radius=8,
            border_width=1,
            border_color=BORDER_COLOR,
            font=ctk.CTkFont(size=10, family="Consolas"),
            text_color=TEXT_PRIMARY,
            fg_color="#fafafa",
        )
        self._result_textbox.pack(fill=tk.BOTH, expand=True, pady=(0, 16))


        self._copy_btn = ctk.CTkButton(
            result_frame,
            text="СКОПИРОВАТЬ ACCESS TOKEN",
            command=self._copy_token,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            width=280,
        )
        self._copy_btn.pack(pady=(0, 12))


        self._copy_btn.configure(state=tk.DISABLED)

    def refresh(self, config: Config) -> None:
        self._config = config

    def update_token_display(self, token: str) -> None:
        
        if not token:
            return
        self._tokens["access_token"] = token
        self._copy_btn.configure(state=tk.NORMAL)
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
        self._get_btn.configure(state=state)

    def _get_tokens(self) -> None:
        code = self._code_var.get().strip()
        if not code:
            messagebox.showerror("Ошибка", "Введите код авторизации")
            return

        self._get_btn.configure(state=tk.DISABLED)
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
            self._copy_btn.configure(state=tk.NORMAL)
            self._on_token_received(data["access_token"], data.get("refresh_token", ""))
            messagebox.showinfo("Успех", "Токен получен и применён!")
        except HHApiError as e:
            self._show_text(f"ОШИБКА HH.ru:\n{e}")
            messagebox.showerror("Ошибка HH.ru", str(e))
        except Exception as e:
            self._show_text(f"ОШИБКА СОЕДИНЕНИЯ:\n{e}")
            messagebox.showerror("Ошибка соединения", str(e))
        finally:
            self._on_code_change()

    def _show_result(self, data: dict) -> None:
        access = data.get("access_token", "")
        refresh = data.get("refresh_token", "")
        expires = data.get("expires_in", 0)
        lines = [
            "Токены успешно получены!\n\n",
            f"Access Token:\n{access}\n",
        ]
        if refresh:
            lines.append(f"Refresh Token:\n{refresh}\n")
        lines.append(f"Действителен: {expires // 3600} часов ({expires} сек)")
        lines.append(f"Получен: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")
        self._show_text("".join(lines))

    def _show_text(self, text: str) -> None:
        self._result_textbox.delete("1.0", tk.END)
        self._result_textbox.insert("1.0", text)

    def _copy_token(self) -> None:
        token = self._tokens.get("access_token", "")
        if token:
            self._copy_entry = ctk.CTkEntry(self._result_textbox, text=token)
            self._copy_entry.clipboard_clear()
            self._copy_entry.clipboard_append(token)
            messagebox.showinfo("Скопировано", "Access Token скопирован в буфер обмена!")

    def _clear(self) -> None:
        self._code_var.set("")
        self._tokens = {}
        self._show_text("")
        self._get_btn.configure(state=tk.DISABLED)
        self._copy_btn.configure(state=tk.DISABLED)



TokenTab = TokenTabModern
