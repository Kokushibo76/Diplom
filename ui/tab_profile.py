from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from app.auth_service import User
from app.db_client import DBClient
from ui.rounded_button import RoundedButton

ACCENT_PRIMARY = "#4f46e5"
ACCENT_PRIMARY_DARK = "#4338ca"
SURFACE_BG = "#f5f3ff"
CARD_BG = "#ffffff"
TEXT_PRIMARY = "#1f2937"
TEXT_SECONDARY = "#6b7280"
BORDER_COLOR = "#e5e7eb"


class ProfileTab:

    def __init__(self, parent: tk.Widget, user: User = None, logout_callback=None, db_client: DBClient = None):
        self.user = user
        self.logout_callback = logout_callback
        self.db_client = db_client
        self.parent = parent
        self._is_logout_dialog_open = False
        self._build(parent)

    def _build(self, parent: tk.Widget) -> None:
        container = tk.Frame(parent, bg=SURFACE_BG)
        container.pack(fill=tk.BOTH, expand=True)

        shell = tk.Frame(container, bg=SURFACE_BG)
        shell.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)

        title = tk.Label(
            shell,
            text="Профиль пользователя",
            font=("Segoe UI", 24, "bold"),
            bg=SURFACE_BG,
            fg=ACCENT_PRIMARY_DARK,
        )
        title.pack(pady=(4, 18))

        content_card = tk.Frame(shell, bg=CARD_BG, highlightbackground=BORDER_COLOR, highlightthickness=1)
        content_card.pack(fill=tk.BOTH, expand=True)

        left_panel = tk.Frame(content_card, bg="#faf5ff", width=250, highlightbackground=BORDER_COLOR, highlightthickness=1)
        left_panel.pack(side=tk.LEFT, fill=tk.Y)
        left_panel.pack_propagate(False)

        full_name = self._safe_value(
            f"{getattr(self.user, 'last_name', '')} {getattr(self.user, 'first_name', '')} {getattr(self.user, 'middle_name', '')}"
        )
        role_name = self._safe_value(getattr(self.user, "role_name", "")).capitalize()
        login = self._safe_value(getattr(self.user, "login", ""))
        phone = self._safe_value(getattr(self.user, "phone", ""))
        email = self._safe_value(getattr(self.user, "email", ""))

        avatar = tk.Canvas(left_panel, width=96, height=96, bg="#faf5ff", highlightthickness=0, bd=0)
        avatar.pack(pady=(34, 10))
        avatar.create_oval(4, 4, 92, 92, fill=ACCENT_PRIMARY, outline="")
        avatar.create_text(48, 48, text=self._initials(full_name), fill="white", font=("Segoe UI", 24, "bold"))

        tk.Label(
            left_panel,
            text=full_name,
            font=("Segoe UI", 12, "bold"),
            bg="#faf5ff",
            fg=TEXT_PRIMARY,
            wraplength=210,
            justify=tk.CENTER,
        ).pack(padx=18, pady=(4, 6))
        tk.Label(
            left_panel,
            text=role_name,
            font=("Segoe UI", 11),
            bg="#faf5ff",
            fg=TEXT_SECONDARY,
        ).pack(pady=(0, 4))
        tk.Label(
            left_panel,
            text=f"@{login}",
            font=("Segoe UI", 10),
            bg="#faf5ff",
            fg="#8b5cf6",
        ).pack()

        right_panel = tk.Frame(content_card, bg=CARD_BG)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=24, pady=22)

        info_title = tk.Label(
            right_panel,
            text="Личные данные",
            font=("Segoe UI", 14, "bold"),
            bg=CARD_BG,
            fg=TEXT_PRIMARY,
        )
        info_title.pack(anchor=tk.W, pady=(0, 14))

        grid = tk.Frame(right_panel, bg=CARD_BG)
        grid.pack(fill=tk.X)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        self._info_item(grid, 0, 0, "ФИО", full_name)
        self._info_item(grid, 0, 1, "Телефон", phone)
        self._info_item(grid, 1, 0, "Роль", role_name)
        self._info_item(grid, 1, 1, "Email", email)
        self._info_item(grid, 2, 0, "Логин", login)
        self._info_item(grid, 2, 1, "Статус", "Активен")

        buttons_frame = tk.Frame(right_panel, bg=CARD_BG)
        buttons_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(24, 0))

        buttons_inner = tk.Frame(buttons_frame, bg=CARD_BG)
        buttons_inner.pack(anchor="center")

        RoundedButton(
            buttons_inner,
            text="РЕДАКТИРОВАТЬ ПРОФИЛЬ",
            command=self._edit_profile,
            width=220,
            height=42,
            radius=12,
            bg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            border_color=ACCENT_PRIMARY,
            border_width=1,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 15))

        RoundedButton(
            buttons_inner,
            text="ВЫЙТИ ИЗ АККАУНТА",
            command=self._logout,
            width=220,
            height=42,
            radius=12,
            bg_color="#dc2626",
            hover_color="#b91c1c",
            border_color="#dc2626",
            border_width=1,
            font=("Segoe UI", 10, "bold"),
        ).pack(side=tk.LEFT)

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
        item = tk.Frame(parent, bg=CARD_BG)
        item.grid(row=row, column=col, sticky="nsew", padx=(0 if col == 0 else 8), pady=8)
        tk.Label(
            item,
            text=label,
            font=("Segoe UI", 10, "bold"),
            bg=CARD_BG,
            fg=TEXT_SECONDARY,
            anchor=tk.W,
        ).pack(anchor=tk.W, pady=(0, 4))
        value_box = tk.Frame(item, bg="#f9fafb", highlightbackground=BORDER_COLOR, highlightthickness=1)
        value_box.pack(fill=tk.X)
        tk.Label(
            value_box,
            text=value,
            font=("Segoe UI", 11),
            bg="#f9fafb",
            fg=TEXT_PRIMARY,
            anchor=tk.W,
            padx=10,
            pady=8,
        ).pack(fill=tk.X)

    def _logout(self, event=None) -> None:
        
        if self._is_logout_dialog_open:
            return
        self._is_logout_dialog_open = True
        self._show_logout_dialog()

    def _show_logout_dialog(self) -> None:
        dialog = tk.Toplevel()
        dialog.title("Подтверждение")
        dialog.geometry("350x180")
        dialog.resizable(False, False)


        def on_dialog_close():
            self._is_logout_dialog_open = False
            dialog.destroy()

        dialog.protocol("WM_DELETE_WINDOW", on_dialog_close)
        dialog.configure(bg="#ffffff", highlightbackground="#e2e8e6", highlightthickness=2)
        dialog.overrideredirect(True)
        dialog.transient()
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (350 // 2)
        y = (dialog.winfo_screenheight() // 2) - (180 // 2)
        dialog.geometry(f"350x180+{x}+{y}")

        try:
            import ctypes
            hwnd = dialog.winfo_id()
            w = dialog.winfo_width()
            h = dialog.winfo_height()
            rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, 12, 12)
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
        except Exception:
            pass

        ttk.Label(
            dialog,
            text="Подтверждение выхода",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
            background="#ffffff",
        ).pack(pady=(20, 10))

        ttk.Label(
            dialog,
            text="Выйти из аккаунта?",
            font=("Segoe UI", 11),
            background="#ffffff",
        ).pack(pady=(0, 20))

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="ВЫЙТИ",
            command=lambda: self._confirm_logout(dialog),
            width=100,
            height=36,
            radius=12,
            bg_color="#dc2626",
            hover_color="#b91c1c",
            border_color="#dc2626",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=10)

        RoundedButton(
            button_frame,
            text="ОТМЕНА",
            command=on_dialog_close,
            width=100,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.LEFT, padx=10)

    def _refresh_profile_ui(self):
        
        for widget in self.parent.winfo_children():
            widget.destroy()
        self._build(self.parent)

    def _confirm_logout(self, dialog) -> None:
        self._is_logout_dialog_open = False
        dialog.destroy()
        if self.logout_callback:
            self.logout_callback()

    def _edit_profile(self) -> None:
        dialog = tk.Toplevel()
        dialog.title("Редактирование профиля")
        dialog.geometry("450x400")
        dialog.resizable(False, False)
        dialog.configure(bg="#ffffff")
        dialog.transient()
        dialog.grab_set()

        ttk.Label(
            dialog,
            text="Редактирование профиля",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(20, 20))

        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        entries = {}

        if self.user:
            fields_to_edit = [
                ("Фамилия:", self.user.last_name),
                ("Имя:", self.user.first_name),
                ("Отчество:", self.user.middle_name),
                ("Телефон:", self.user.phone),
                ("Email:", self.user.email),
            ]

            for label_text, value in fields_to_edit:
                ttk.Label(
                    main_frame,
                    text=label_text,
                    font=("Segoe UI", 10),
                ).grid(row=len(entries), column=0, padx=(0, 15), pady=8, sticky="w")
                entry = ttk.Entry(main_frame, width=25, font=("Segoe UI", 10))
                entry.insert(0, value)
                entry.grid(row=len(entries), column=1, padx=0, pady=8, sticky="ew")
                entries[label_text] = entry

        main_frame.grid_columnconfigure(1, weight=1)

        def save_profile():
            if not self.db_client or not self.user:
                messagebox.showerror("Ошибка", "Нет подключения к базе данных")
                return

            def _entry_value(key: str) -> str:
                entry = entries.get(key)
                return entry.get().strip() if entry else ""

            last_name = _entry_value("Фамилия:")
            first_name = _entry_value("Имя:")
            middle_name = _entry_value("Отчество:")
            phone = _entry_value("Телефон:")
            email = _entry_value("Email:")

            if not last_name or not first_name:
                messagebox.showwarning("Предупреждение", "Фамилия и имя обязательны для заполнения")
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
                messagebox.showerror("Ошибка", "Не удалось обновить профиль. Проверьте логи.")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="СОХРАНИТЬ",
            command=save_profile,
            width=120,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=10)

        RoundedButton(
            button_frame,
            text="ОТМЕНА",
            command=dialog.destroy,
            width=100,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=10)
