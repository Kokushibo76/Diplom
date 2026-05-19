from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional
import customtkinter as ctk

from app.auth_service import AuthService
from app.db_client import DBClient
from app.config import Config


class AuthWindowModern:

    def __init__(self, root: tk.Tk, config: Config):
        self.root = root
        self.config = config
        self.auth_service = AuthService(config.db)
        self.db_client = DBClient(config.db)
        self.on_success: Optional[Callable] = None
        self._password_visible = False
        self._registration_window = None

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._center_window()

    def _build_ui(self) -> None:
        self.root.title("Авторизация")
        self.root.configure(fg_color="#f0f2f5")
        self.root.resizable(False, False)

        container = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        container.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(container, width=260, corner_radius=0, fg_color="#4f46e5")
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)
        self._build_left_panel(left_panel)

        right_panel = ctk.CTkFrame(container, corner_radius=0, fg_color="#ffffff")
        right_panel.pack(side="left", fill="both", expand=True)
        self._build_right_panel(right_panel)

        self.root.bind("<Return>", lambda e: self._login())
        self.login_entry.focus()

    def _build_left_panel(self, parent) -> None:
        inner = ctk.CTkFrame(parent, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=28)

        ctk.CTkLabel(
            inner,
            text="HR",
            font=ctk.CTkFont(size=44, weight="bold"),
            text_color="#ffffff"
        ).pack(anchor="w", pady=(20, 0))

        ctk.CTkLabel(
            inner,
            text="Department",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#c7d2fe"
        ).pack(anchor="w", pady=(0, 30))

        ctk.CTkLabel(
            inner,
            text="Система управления\nперсоналом",
            font=ctk.CTkFont(size=13),
            text_color="#a5b4fc",
            justify="left"
        ).pack(anchor="w", pady=(0, 40))

        decor = ctk.CTkCanvas(inner, width=80, height=4, bg="#4f46e5", highlightthickness=0, bd=0)
        decor.pack(anchor="w", pady=(0, 20))
        decor.create_rectangle(0, 0, 80, 4, fill="#818cf8", outline="")

        ctk.CTkLabel(
            inner,
            text="v2.0",
            font=ctk.CTkFont(size=11),
            text_color="#818cf8"
        ).pack(anchor="w", side="bottom")

    def _build_right_panel(self, parent) -> None:
        form = ctk.CTkFrame(parent, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=36, pady=36)

        ctk.CTkLabel(
            form,
            text="Вход в систему",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#1e1b4b"
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            form,
            text="Введите данные для авторизации",
            font=ctk.CTkFont(size=13),
            text_color="#6b7280"
        ).pack(anchor="w", pady=(0, 36))

        ctk.CTkLabel(
            form,
            text="Логин",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#374151",
            anchor="w"
        ).pack(anchor="w", pady=(0, 6))

        self.login_entry = ctk.CTkEntry(
            form,
            placeholder_text="Введите логин",
            width=320,
            height=42,
            font=ctk.CTkFont(size=14),
            corner_radius=8,
            border_color="#d1d5db",
            fg_color="#f9fafb"
        )
        self.login_entry.pack(anchor="w", pady=(0, 18))

        ctk.CTkLabel(
            form,
            text="Пароль",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#374151",
            anchor="w"
        ).pack(anchor="w", pady=(0, 6))

        password_frame = ctk.CTkFrame(form, fg_color="transparent")
        password_frame.pack(anchor="w", pady=(0, 6))

        self.password_entry = ctk.CTkEntry(
            password_frame,
            placeholder_text="Введите пароль",
            show="*",
            width=272,
            height=42,
            font=ctk.CTkFont(size=14),
            corner_radius=8,
            border_color="#d1d5db",
            fg_color="#f9fafb"
        )
        self.password_entry.pack(side="left", padx=(0, 6))

        self.toggle_btn = ctk.CTkButton(
            password_frame,
            width=42,
            height=42,
            corner_radius=8,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#6b7280",
            font=ctk.CTkFont(size=18),
            text="\u25CF",
            command=self._toggle_password
        )
        self.toggle_btn.pack(side="left")

        self.error_label = ctk.CTkLabel(
            form,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444",
            anchor="w"
        )
        self.error_label.pack(anchor="w", pady=(4, 4))

        self.remember_var = ctk.BooleanVar()
        ctk.CTkCheckBox(
            form,
            text="Запомнить меня",
            variable=self.remember_var,
            font=ctk.CTkFont(size=13),
            text_color="#6b7280",
            checkbox_width=18,
            checkbox_height=18,
            corner_radius=4,
            fg_color="#4f46e5",
            hover_color="#4338ca",
            border_color="#d1d5db"
        ).pack(anchor="w", pady=(8, 24))

        self.login_button = ctk.CTkButton(
            form,
            text="Войти",
            command=self._login,
            width=320,
            height=56,
            font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=10,
            fg_color="#4f46e5",
            hover_color="#4338ca",
            text_color="#ffffff"
        )
        self.login_button.pack(anchor="w")

        self.register_button = ctk.CTkButton(
            form,
            text="Регистрация",
            command=self._open_registration_window,
            width=320,
            height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151"
        )
        self.register_button.pack(anchor="w", pady=(12, 0))

    def _toggle_password(self) -> None:
        self._password_visible = not self._password_visible
        if self._password_visible:
            self.password_entry.configure(show="")
            self.toggle_btn.configure(text="\u25CB")
        else:
            self.password_entry.configure(show="*")
            self.toggle_btn.configure(text="\u25CF")

    def _center_window(self) -> None:
        self.root.update_idletasks()
        w, h = 680, 560
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _login(self) -> None:
        login = self.login_entry.get().strip()
        password = self.password_entry.get().strip()

        self.error_label.configure(text="")

        if not login or not password:
            self.error_label.configure(text="Заполните все поля")
            return

        user = self.auth_service.authenticate(login, password)

        if user:
            self.root.withdraw()
            if self.on_success:
                self.on_success(user)
        else:
            self.error_label.configure(text="Неверный логин или пароль")
            self.password_entry.delete(0, tk.END)
            self.password_entry.focus()

    def _open_registration_window(self) -> None:
        if self._registration_window and self._registration_window.winfo_exists():
            self._registration_window.lift()
            self._registration_window.focus_force()
            return

        self._registration_window = ctk.CTkToplevel(self.root)
        self._registration_window.title("Заявка на регистрацию")
        self._registration_window.geometry("520x640")
        self._registration_window.resizable(False, False)
        self._registration_window.configure(fg_color="#f9fafb")
        self._registration_window.transient(self.root)
        self._registration_window.grab_set()

        form = ctk.CTkScrollableFrame(self._registration_window, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            form,
            text="Заявка на регистрацию",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#1e1b4b",
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            form,
            text="После отправки заявки администратор примет решение",
            font=ctk.CTkFont(size=13),
            text_color="#6b7280",
        ).pack(anchor="w", pady=(0, 18))

        fields = [
            ("Фамилия", "last_name"),
            ("Имя", "first_name"),
            ("Отчество", "middle_name"),
            ("Телефон", "phone"),
            ("Email", "email"),
            ("Логин", "login"),
            ("Пароль", "password"),
            ("Подтверждение пароля", "password_confirm"),
        ]
        entries = {}
        for label_text, key in fields:
            ctk.CTkLabel(
                form,
                text=label_text,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color="#374151",
            ).pack(anchor="w", pady=(0, 4))

            is_password = "password" in key
            entry = ctk.CTkEntry(
                form,
                width=460,
                height=40,
                corner_radius=8,
                fg_color="#ffffff",
                border_color="#d1d5db",
                show="*" if is_password else "",
            )
            entry.pack(anchor="w", pady=(0, 12))
            entries[key] = entry

        status_label = ctk.CTkLabel(
            form,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444",
        )
        status_label.pack(anchor="w", pady=(0, 10))

        action_row = ctk.CTkFrame(form, fg_color="transparent")
        action_row.pack(fill="x")

        def close_window() -> None:
            if self._registration_window and self._registration_window.winfo_exists():
                self._registration_window.destroy()
                self._registration_window = None

        def submit_registration() -> None:
            status_label.configure(text="")
            data = {key: widget.get().strip() for key, widget in entries.items()}
            required_keys = ["last_name", "first_name", "phone", "email", "login", "password", "password_confirm"]

            if any(not data[k] for k in required_keys):
                status_label.configure(text="Заполните обязательные поля")
                return
            if data["password"] != data["password_confirm"]:
                status_label.configure(text="Пароли не совпадают")
                return
            if len(data["password"]) < 6:
                status_label.configure(text="Пароль должен быть не менее 6 символов")
                return

            if not self.db_client.connect():
                status_label.configure(text="Нет подключения к базе данных")
                return
            try:
                created = self.db_client.create_registration_request(
                    last_name=data["last_name"],
                    first_name=data["first_name"],
                    middle_name=data["middle_name"],
                    phone=data["phone"],
                    email=data["email"],
                    login=data["login"],
                    password=data["password"],
                )
            finally:
                self.db_client.disconnect()

            if created:
                messagebox.showinfo(
                    "Заявка отправлена",
                    "Заявка на регистрацию отправлена администратору. Ожидайте подтверждения.",
                )
                close_window()
            else:
                status_label.configure(text="Не удалось отправить заявку. Проверьте логин/email.")

        ctk.CTkButton(
            action_row,
            text="Отправить заявку",
            command=submit_registration,
            width=220,
            height=42,
            corner_radius=10,
            fg_color="#4f46e5",
            hover_color="#4338ca",
            text_color="#ffffff",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            action_row,
            text="Отмена",
            command=close_window,
            width=120,
            height=42,
            corner_radius=10,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left", padx=(8, 0))

    def show(self) -> None:
        self._clear_fields()
        self.root.deiconify()

    def _clear_fields(self) -> None:
        self.login_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.error_label.configure(text="")
        self.login_entry.focus()

    def hide(self) -> None:
        self.root.withdraw()


class AuthWindow:
    def __init__(self, root: tk.Tk, config: Config):
        self.ctk_root = ctk.CTk()
        self.ctk_root.title("Авторизация")
        self.ctk_root.resizable(False, False)

        root.withdraw()

        self.modern_auth = AuthWindowModern(self.ctk_root, config)
        self.modern_auth.on_success = self._on_success
        self.original_root = root
        self.on_success = None

    def _on_success(self, user):
        self.original_root.deiconify()
        if self.on_success:
            self.on_success(user)
        self.ctk_root.destroy()

    def show(self):
        self.modern_auth.show()

    def hide(self):
        self.modern_auth.hide()
