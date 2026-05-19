from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from app.auth_service import User
from app.db_client import DBClient
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    BUTTON_HEIGHT,
    BUTTON_RADIUS,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)


class ProfileTabModern:

    def __init__(self, parent: tk.Widget, user: User = None, logout_callback=None, db_client: DBClient = None):
        self.user = user
        self.logout_callback = logout_callback
        self.db_client = db_client
        self.parent = parent
        self._is_logout_dialog_open = False
        self._build(parent)

    def _build(self, parent: tk.Widget) -> None:
        container = ctk.CTkFrame(parent, fg_color="#f5f3ff", corner_radius=0)
        container.pack(fill=tk.BOTH, expand=True)

        shell = ctk.CTkFrame(container, fg_color="transparent")
        shell.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)

        title_label = ctk.CTkLabel(
            shell,
            text="Профиль пользователя",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=ACCENT_PRIMARY_DARK,
        )
        title_label.pack(pady=(4, 18))

        main_content = ctk.CTkFrame(shell, fg_color="#ffffff", corner_radius=12, border_width=1, border_color="#e5e7eb")
        main_content.pack(fill=tk.BOTH, expand=True)

        left_panel = ctk.CTkFrame(main_content, width=250, fg_color="#faf5ff", corner_radius=0, border_width=1, border_color="#e5e7eb")
        left_panel.pack(side=tk.LEFT, fill=tk.Y)
        left_panel.pack_propagate(False)

        full_name = self._safe_value(
            f"{getattr(self.user, 'last_name', '')} {getattr(self.user, 'first_name', '')} {getattr(self.user, 'middle_name', '')}"
        )
        role_name = self._safe_value(getattr(self.user, "role_name", "")).capitalize()
        login = self._safe_value(getattr(self.user, "login", ""))
        phone = self._safe_value(getattr(self.user, "phone", ""))
        email = self._safe_value(getattr(self.user, "email", ""))

        avatar = ctk.CTkLabel(
            left_panel,
            text=self._initials(full_name),
            width=96,
            height=96,
            corner_radius=48,
            font=ctk.CTkFont(size=28, weight="bold"),
            fg_color=ACCENT_PRIMARY,
            text_color="#ffffff",
        )
        avatar.pack(pady=(34, 10))
        ctk.CTkLabel(left_panel, text=full_name, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_PRIMARY, wraplength=210).pack(padx=18, pady=(4, 6))
        ctk.CTkLabel(left_panel, text=role_name, font=ctk.CTkFont(size=11), text_color=TEXT_SECONDARY).pack()
        ctk.CTkLabel(left_panel, text=f"@{login}", font=ctk.CTkFont(size=10), text_color="#8b5cf6").pack(pady=(4, 0))

        right_panel = ctk.CTkFrame(main_content, fg_color="transparent")
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=24, pady=22)

        ctk.CTkLabel(right_panel, text="Личные данные", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor=tk.W, pady=(0, 12))

        grid = ctk.CTkFrame(right_panel, fg_color="transparent")
        grid.pack(fill=tk.X)
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        self._info_item(grid, 0, 0, "ФИО", full_name)
        self._info_item(grid, 0, 1, "Телефон", phone)
        self._info_item(grid, 1, 0, "Роль", role_name)
        self._info_item(grid, 1, 1, "Email", email)
        self._info_item(grid, 2, 0, "Логин", login)
        self._info_item(grid, 2, 1, "Статус", "Активен")

        buttons_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(24, 0))

        buttons_inner = ctk.CTkFrame(buttons_frame, fg_color="transparent")
        buttons_inner.pack(expand=True)

        edit_btn = ctk.CTkButton(
            buttons_inner,
            text="Редактировать профиль",
            command=self._edit_profile,
            width=220,
            height=42,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=10,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
        )
        edit_btn.pack(side=tk.LEFT, padx=(0, 15))

        logout_btn = ctk.CTkButton(
            buttons_inner,
            text="Выйти из аккаунта",
            command=self._logout,
            width=220,
            height=42,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=10,
            fg_color=("#dc2626", "#b91c1c"),
            hover_color=("#b91c1c", "#991b1b")
        )
        logout_btn.pack(side=tk.LEFT)

    @staticmethod
    def _safe_value(value: str) -> str:
        value = (value or "").strip()
        return value if value else "Не указано"

    @staticmethod
    def _initials(full_name: str) -> str:
        if not full_name or full_name == "Не указано":
            return "?"
        parts = [p for p in full_name.split() if p]
        if not parts:
            return "?"
        if len(parts) == 1:
            return parts[0][:1].upper()
        return (parts[0][:1] + parts[1][:1]).upper()

    def _info_item(self, parent: tk.Widget, row: int, col: int, label: str, value: str) -> None:
        item = ctk.CTkFrame(parent, fg_color="transparent")
        item.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 8), pady=8)
        ctk.CTkLabel(item, text=label, font=ctk.CTkFont(size=10, weight="bold"), text_color=TEXT_SECONDARY).pack(anchor=tk.W, pady=(0, 4))
        value_box = ctk.CTkFrame(item, fg_color="#f9fafb", border_width=1, border_color="#e5e7eb", corner_radius=8)
        value_box.pack(fill=tk.X)
        ctk.CTkLabel(value_box, text=value, font=ctk.CTkFont(size=11), text_color=TEXT_PRIMARY).pack(anchor=tk.W, padx=10, pady=8)

    def _logout(self, event=None) -> None:
        
        if self._is_logout_dialog_open:
            return
        self._is_logout_dialog_open = True
        self._show_logout_dialog()

    def _show_logout_dialog(self) -> None:
        dialog = ctk.CTkToplevel()
        dialog.title("Подтверждение")
        dialog.geometry("400x220")
        dialog.resizable(False, False)


        def on_dialog_close():
            self._is_logout_dialog_open = False
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (dialog.winfo_screenheight() // 2) - (220 // 2)
        dialog.geometry(f"400x220+{x}+{y}")

        container = ctk.CTkFrame(dialog, corner_radius=10)
        container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        title = ctk.CTkLabel(
            container,
            text="Подтверждение выхода",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        title.pack(pady=(20, 10))

        message = ctk.CTkLabel(
            container,
            text="Выйти из аккаунта?",
            font=ctk.CTkFont(size=13)
        )
        message.pack(pady=(0, 20))

        button_frame = ctk.CTkFrame(container, fg_color="transparent")
        button_frame.pack(pady=(0, 20))

        confirm_btn = ctk.CTkButton(
            button_frame,
            text="Выйти",
            command=lambda: self._confirm_logout(dialog),
            width=130,
            height=42,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=8,
            fg_color=("#dc2626", "#b91c1c"),
            hover_color=("#b91c1c", "#991b1b")
        )
        confirm_btn.pack(side=tk.LEFT, padx=10)

        cancel_btn = ctk.CTkButton(
            button_frame,
            text="Отмена",
            command=on_dialog_close,
            width=130,
            height=42,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=8
        )
        cancel_btn.pack(side=tk.LEFT, padx=10)

    def _confirm_logout(self, dialog) -> None:
        self._is_logout_dialog_open = False
        dialog.destroy()
        if self.logout_callback:
            self.logout_callback()

    def _refresh_profile_ui(self) -> None:
        

        for widget in self.parent.winfo_children():
            widget.destroy()
        self._build(self.parent)

    def _edit_profile(self) -> None:
        dialog = ctk.CTkToplevel()
        dialog.title("Редактирование профиля")
        dialog.geometry("500x500")
        dialog.resizable(False, False)
        dialog.configure(fg_color="#ffffff")


        container = ctk.CTkFrame(dialog, fg_color="#ffffff", corner_radius=0)
        container.pack(fill=tk.BOTH, expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=0)


        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Редактирование профиля",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e1b4b"
        ).grid(row=0, column=0, sticky="w", pady=(0, 16))


        scroll_frame = ctk.CTkScrollableFrame(
            container,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.grid(row=0, column=0, sticky="nsew", padx=24, pady=(60, 80))

        entries = {}

        if self.user:
            fields_to_edit = [
                ("Фамилия", self.user.last_name),
                ("Имя", self.user.first_name),
                ("Отчество", self.user.middle_name),
                ("Телефон", self.user.phone),
                ("Email", self.user.email),
            ]

            for idx, (label_text, value) in enumerate(fields_to_edit):
                ctk.CTkLabel(
                    scroll_frame,
                    text=label_text,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color="#374151"
                ).pack(anchor="w", pady=(16 if idx == 0 else 8, 4))
                entry = ctk.CTkEntry(
                    scroll_frame,
                    height=38,
                    corner_radius=8,
                    fg_color="#ffffff",
                    border_color="#d1d5db"
                )
                entry.pack(fill="x", pady=(0, 0))
                entry.insert(0, value or "")
                entries[label_text] = entry


        status_label = ctk.CTkLabel(
            scroll_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444"
        )
        status_label.pack(anchor="w", pady=(12, 8))


        button_panel = ctk.CTkFrame(container, fg_color="#f9fafb", corner_radius=0, height=70)
        button_panel.grid(row=0, column=0, sticky="sew", padx=0, pady=(0, 0))
        button_panel.grid_propagate(False)
        button_panel.grid_columnconfigure(0, weight=1)

        btn_container = ctk.CTkFrame(button_panel, fg_color="transparent")
        btn_container.grid(row=0, column=0, sticky="e", padx=24, pady=16)

        def save_profile():
            status_label.configure(text="")
            if not self.db_client or not self.user:
                status_label.configure(text="Нет подключения к базе данных")
                return


            last_name = entries["Фамилия"].get().strip()
            first_name = entries["Имя"].get().strip()
            middle_name = entries["Отчество"].get().strip()
            phone = entries["Телефон"].get().strip()
            email = entries["Email"].get().strip()


            if not last_name or not first_name:
                status_label.configure(text="Фамилия и имя обязательны для заполнения")
                return


            user_id = getattr(self.user, 'id', None)
            login = getattr(self.user, 'login', '')
            role_id = getattr(self.user, 'role_id', 2)

            print(f"[DEBUG] Updating user {user_id}: last_name={last_name}, first_name={first_name}, email={email}, phone={phone}")

            success = self.db_client.update_user(
                user_id=user_id,
                last_name=last_name,
                first_name=first_name,
                middle_name=middle_name,
                phone=phone,
                email=email,
                login=login,
                role_id=role_id
            )

            if success:

                self.user.last_name = last_name
                self.user.first_name = first_name
                self.user.middle_name = middle_name
                self.user.phone = phone
                self.user.email = email
                self.user.full_name = f"{last_name} {first_name} {middle_name}".strip()

                messagebox.showinfo("Успех", "Профиль успешно обновлен")
                dialog.destroy()


                self._refresh_profile_ui()
            else:
                status_label.configure(text="Не удалось обновить профиль. Проверьте логи.")

        ctk.CTkButton(
            btn_container,
            text="Сохранить",
            command=save_profile,
            width=140,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            btn_container,
            text="Отмена",
            command=dialog.destroy,
            width=120,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left", padx=(10, 0))


class ProfileTab(ProfileTabModern):
    def __init__(self, parent: tk.Widget, user: User = None, logout_callback=None, db_client: DBClient = None):

        ctk_parent = tk.Frame(parent, bg="#f8f9fa")
        ctk_parent.pack(fill=tk.BOTH, expand=True)


        self.modern = ProfileTabModern(ctk_parent, user, logout_callback, db_client)


        self.user = user
        self.logout_callback = logout_callback
        self.db_client = db_client
        self.parent = ctk_parent

    def _refresh_profile_ui(self):
        

        for widget in self.parent.winfo_children():
            widget.destroy()
        self.modern._build(self.parent)
