from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk, messagebox
import ctypes
from datetime import datetime
from typing import Optional, Dict, Any, List
import customtkinter as ctk

from app.auth_service import User
from app.db_client import DBClient
from ui.tab_profile_modern import ProfileTab
from ui.tab_distribution_modern import DistributionTab
from ui.modern_table import ModernTable
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    BORDER_COLOR,
    BUTTON_HEIGHT,
    BUTTON_RADIUS,
    CONTROL_GAP,
    DANGER_COLOR,
    FONT_BUTTON,
    PAGE_PAD_X,
    TABLE_PAD_BOTTOM,
    apply_treeview_style,
)


class AdminWindowModern:

    def __init__(self, root: tk.Tk, user: User, config, logout_handler=None, parent_window=None):
        self.root = root
        self.user = user
        self.config = config
        self.db_client = DBClient(config.db)
        self.employees_data: List[Dict[str, Any]] = []
        self.users_data: List[Dict[str, Any]] = []
        self.roles_data: List[Dict[str, Any]] = []
        self.registration_requests_data: List[Dict[str, Any]] = []
        self.password_recovery_requests_data: List[Dict[str, Any]] = []
        self.logout_handler = logout_handler
        self.parent_window = parent_window
        self.current_tab = "main"
        self.current_sub_tab = "employees"
        self.nav_buttons = {}
        self._after_ids: List[int] = []
        self._is_logout_dialog_open = False

        self.db_client.connect()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._center_window()
        self._load_employees()
        self._load_users()
        self._load_roles()
        self.root.protocol("WM_DELETE_WINDOW", self._handle_logout)

    def _build_ui(self) -> None:
        self.root.title(f"HR Department - {self.user.full_name}")
        self.root.geometry("1200x700")
        self.root.resizable(True, True)
        self._set_root_background("#eef2ff")

        self.container = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        self.container.pack(fill="both", expand=True)

        self._build_sidebar(self.container)

        self.main_area = ctk.CTkFrame(self.container, corner_radius=0, fg_color="#eef2ff")
        self.main_area.pack(fill="both", expand=True)

        self._build_header(self.main_area)
        self._build_content_area(self.main_area)

    def _set_root_background(self, color: str) -> None:
        """Set root background for both CTk and classic Tk roots."""
        try:
            self.root.configure(fg_color=color)
        except tk.TclError:
            self.root.configure(bg=color)

    def _build_sidebar(self, parent) -> None:
        self.sidebar = ctk.CTkFrame(parent, width=236, corner_radius=0, fg_color="#312e81")
        self.sidebar.place(x=0, y=0, relheight=1.0)
        self.sidebar.pack_propagate(False)
        self.sidebar_visible = False

        inner = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=0, pady=0)

        brand_frame = ctk.CTkFrame(inner, fg_color="transparent")
        brand_frame.pack(fill="x", padx=20, pady=(20, 0))

        top_row = ctk.CTkFrame(brand_frame, fg_color="transparent")
        top_row.pack(fill="x")

        ctk.CTkLabel(top_row, text="HR", font=ctk.CTkFont(size=30, weight="bold"), text_color="#ffffff").pack(side="left")
        ctk.CTkButton(
            top_row, text="\u2715", command=self._toggle_sidebar,
            width=32, height=32, font=ctk.CTkFont(size=16, weight="bold"),
            corner_radius=8, fg_color="transparent", hover_color="#4338ca",
            text_color="#c7d2fe", border_width=1, border_color="#4338ca"
        ).pack(side="right")

        ctk.CTkLabel(brand_frame, text="Department", font=ctk.CTkFont(size=14, weight="bold"), text_color="#c7d2fe").pack(anchor="w")
        ctk.CTkLabel(
            brand_frame,
            text="Панель администратора",
            font=ctk.CTkFont(size=11),
            text_color="#a5b4fc",
        ).pack(anchor="w", pady=(4, 0))

        sep = ctk.CTkCanvas(inner, width=184, height=1, bg="#312e81", highlightthickness=0, bd=0)
        sep.pack(anchor="w", padx=20, pady=(20, 8))
        sep.create_rectangle(0, 0, 184, 1, fill="#6366f1", outline="")

        nav_frame = ctk.CTkFrame(inner, fg_color="transparent")
        nav_frame.pack(fill="x", padx=8)

        for key, label in [("main", "Главная"), ("profile", "Профиль")]:
            btn = ctk.CTkButton(
                nav_frame, text=label, command=lambda k=key: self._switch_tab(k),
                anchor="w", height=42, font=ctk.CTkFont(size=13, weight="bold"), corner_radius=10,
                fg_color="transparent", hover_color="#4338ca", text_color="#c7d2fe"
            )
            btn.pack(fill="x", pady=3, padx=6)
            self.nav_buttons[key] = btn

        ctk.CTkLabel(inner, text=self.user.full_name, font=ctk.CTkFont(size=11), text_color="#818cf8").pack(side="bottom", anchor="w", padx=20, pady=(0, 20))

        self.sidebar.place_forget()

    def _toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar.place_forget()
            self.sidebar_visible = False
        else:
            self.sidebar.place(x=0, y=0, relheight=1.0)
            self.sidebar.lift()
            self.sidebar_visible = True

    def _build_header(self, parent) -> None:
        header = ctk.CTkFrame(parent, height=84, corner_radius=0, fg_color="#eef2ff")
        header.pack(fill="x", padx=20, pady=(16, 8))
        header.pack_propagate(False)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", fill="y", padx=(0, 24), pady=6)

        ctk.CTkButton(
            left, text="\u2630", command=self._toggle_sidebar,
            width=40, height=40, font=ctk.CTkFont(size=18, weight="bold"),
            corner_radius=10, fg_color="#ffffff", hover_color="#e5e7eb",
            text_color="#4f46e5"
        ).pack(side="left", padx=(0, 12), pady=8)

        title_block = ctk.CTkFrame(left, fg_color="transparent")
        title_block.pack(side="left", fill="y", pady=(8, 4))
        self.page_title = ctk.CTkLabel(
            title_block,
            text="Панель администратора",
            font=ctk.CTkFont(size=21, weight="bold"),
            text_color="#1e1b4b",
        )
        self.page_title.pack(anchor="w")
        ctk.CTkLabel(
            title_block,
            text="Управление пользователями и ролями",
            font=ctk.CTkFont(size=12),
            text_color="#6b7280",
        ).pack(anchor="w")
        right = ctk.CTkFrame(header, fg_color="#ffffff", corner_radius=14, border_width=1, border_color=BORDER_COLOR)
        right.pack(side="right", padx=0, pady=6)
        ctk.CTkLabel(right, text=self.user.full_name, font=ctk.CTkFont(size=12, weight="bold"), text_color="#4b5563").pack(side="left", padx=(12, 10), pady=8)
        ctk.CTkButton(
            right,
            text="Выход",
            command=self._handle_logout,
            width=90,
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=10,
            fg_color=DANGER_COLOR,
            hover_color="#dc2626",
            text_color="#ffffff",
        ).pack(side="left", padx=(0, 12), pady=8)

    def _build_content_area(self, parent) -> None:
        self.content_frame = ctk.CTkScrollableFrame(parent, fg_color="#ffffff", corner_radius=16, border_width=1, border_color=BORDER_COLOR, label_text="")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.tab_frames = {}
        self.tab_frames["main"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["profile"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["distribution"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")

        self._build_main_tab(self.tab_frames["main"])
        self._build_profile_tab(self.tab_frames["profile"])
        self._build_distribution_tab(self.tab_frames["distribution"])

        self._switch_tab("main")

    def _build_main_tab(self, parent):
        sub_nav = ctk.CTkFrame(parent, fg_color="transparent", height=40)
        sub_nav.pack(fill="x", padx=PAGE_PAD_X, pady=(16, 12))
        sub_nav.pack_propagate(False)

        self.sub_nav_buttons = {}
        for key, label in [("employees", "Сотрудники"), ("users", "Пользователи"), ("roles", "Роли"), ("requests", "Заявки")]:
            btn = ctk.CTkButton(
                sub_nav, text=label, command=lambda k=key: self._switch_sub_tab(k),
                height=34, font=ctk.CTkFont(size=12, weight="bold"), corner_radius=8,
                fg_color="transparent", hover_color="#e0e7ff", text_color="#6b7280",
                border_width=1, border_color="#d1d5db"
            )
            btn.pack(side="left", padx=(0, CONTROL_GAP))
            self.sub_nav_buttons[key] = btn

        self.sub_tab_frames = {}
        self.sub_tab_frames["employees"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        self.sub_tab_frames["users"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        self.sub_tab_frames["roles"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        self.sub_tab_frames["requests"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)

        self._build_employees_subtab(self.sub_tab_frames["employees"])
        self._build_users_subtab(self.sub_tab_frames["users"])
        self._build_roles_subtab(self.sub_tab_frames["roles"])
        self._build_requests_subtab(self.sub_tab_frames["requests"])

        self._switch_sub_tab("employees")

    @staticmethod
    def _make_action_button(parent, text, command, *, tone: str = "neutral", width: int = 110):
        palette = {
            "neutral": ("#e5e7eb", "#d1d5db", "#374151"),
            "primary": (ACCENT_PRIMARY, ACCENT_PRIMARY_DARK, "#ffffff"),
            "danger": (DANGER_COLOR, "#dc2626", "#ffffff"),
            "success": ("#16a34a", "#15803d", "#ffffff"),
        }
        fg, hover, txt = palette.get(tone, palette["neutral"])
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            width=width,
            height=BUTTON_HEIGHT,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=BUTTON_RADIUS,
            fg_color=fg,
            hover_color=hover,
            text_color=txt,
        )

    @staticmethod
    def _apply_admin_tree_style() -> None:
        style = ttk.Style()
        apply_treeview_style(style)
        style.configure(
            "Admin.Treeview",
            background="#ffffff",
            foreground="#1e1b4b",
            fieldbackground="#ffffff",
            bordercolor=BORDER_COLOR,
            rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Admin.Treeview.Heading",
            background="#f0f2f5",
            foreground=ACCENT_PRIMARY,
            font=("Segoe UI", 10, "bold"),
            bordercolor=BORDER_COLOR,
        )
        style.map("Admin.Treeview", background=[("selected", "#e0e7ff")], foreground=[("selected", ACCENT_PRIMARY)])

    def _build_employees_subtab(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))

        ctk.CTkLabel(header, text="Управление сотрудниками", font=ctk.CTkFont(size=15, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        self._make_action_button(actions, "Обновить", self._load_employees_data, tone="neutral").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Удалить", self._delete_employee, tone="danger").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Изменить", self._edit_employee, tone="primary").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "+ Добавить", self._add_employee, tone="primary", width=120).pack(side="left")

        self._create_employees_table(parent)

    def _create_employees_table(self, parent):

        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "full_name", "header": "ФИО", "width": 220, "anchor": "w"},
            {"key": "position", "header": "Статус", "width": 160, "anchor": "w"},
            {"key": "department", "header": "Отдел", "width": 160, "anchor": "w"},
            {"key": "email", "header": "Email", "width": 220, "anchor": "w"},
        ]

        self.employees_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
        )
        self.employees_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_employees_data()

    def _load_employees_data(self):
        try:
            query = """
            SELECT
                id,
                first_name,
                last_name,
                middle_name,
                age,
                email,
                phone,
                birth_date,
                hire_date,
                department_id
            FROM employees
            ORDER BY last_name, first_name
            """

            self.employees_data = self.db_client.execute_query(query)

            table_data = []
            for employee in self.employees_data:
                first_name = employee.get("first_name", "")
                last_name = employee.get("last_name", "")
                middle_name = employee.get("middle_name", "")
                full_name = f"{last_name} {first_name} {middle_name}".strip()
                table_data.append({
                    "id": employee.get("id", ""),
                    "full_name": full_name,
                    "position": "",
                    "department": str(employee.get("department_id", "")),
                    "email": employee.get("email", ""),
                })

            self.employees_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading employees data: {e}")
            self.employees_table.set_data([{
                "id": "Ошибка",
                "full_name": "Не удалось загрузить данные",
                "position": "",
                "department": "",
                "email": "",
            }])

    def _get_selected_employee(self) -> Optional[Dict[str, Any]]:
        idx, row_data = self.employees_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор сотрудника", "Выберите сотрудника из списка")
            return None
        try:
            employee_id = int(row_data.get("id", 0))
        except (TypeError, ValueError):
            messagebox.showerror("Ошибка", "Неверный ID сотрудника")
            return None
        for employee in getattr(self, 'employees_data', []):
            if employee.get('id') == employee_id:
                return employee
        return None

    def _add_employee(self):
        self._open_employee_form()

    def _edit_employee(self):
        employee = self._get_selected_employee()
        if employee:
            self._open_employee_form(employee)

    def _delete_employee(self):
        employee = self._get_selected_employee()
        if not employee:
            return
        employee_id = employee.get("id")
        if not messagebox.askyesno("Удаление", "Удалить выбранного сотрудника?"):
            return
        if self.db_client.delete_employee(employee_id):
            messagebox.showinfo("Готово", "Сотрудник удален")
            self._load_employees_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось удалить сотрудника")

    def _open_employee_form(self, employee_data: Optional[Dict[str, Any]] = None):
        is_edit = employee_data is not None
        form_win = ctk.CTkToplevel(self.root)
        form_win.title("Редактирование сотрудника" if is_edit else "Добавление сотрудника")
        form_win.geometry("700x650")
        form_win.resizable(False, False)
        form_win.configure(fg_color="#ffffff")
        form_win.transient(self.root)
        form_win.grab_set()

        container = ctk.CTkFrame(form_win, fg_color="transparent", corner_radius=0)
        container.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(container, width=200, corner_radius=0, fg_color="#4f46e5")
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)

        left_inner = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(left_inner, text="HR", font=ctk.CTkFont(size=28, weight="bold"), text_color="#ffffff").pack(anchor="w", pady=(60, 0))
        ctk.CTkLabel(left_inner, text="Department", font=ctk.CTkFont(size=12, weight="bold"), text_color="#c7d2fe").pack(anchor="w")

        decor = ctk.CTkCanvas(left_inner, width=50, height=4, bg="#4f46e5", highlightthickness=0, bd=0)
        decor.pack(anchor="w", pady=(20, 20))
        decor.create_rectangle(0, 0, 50, 4, fill="#818cf8", outline="")

        ctk.CTkLabel(left_inner, text="v2.0", font=ctk.CTkFont(size=10), text_color="#818cf8").pack(anchor="w", side="bottom")

        right_panel = ctk.CTkFrame(container, corner_radius=0, fg_color="#ffffff")
        right_panel.pack(side="left", fill="both", expand=True)

        content = ctk.CTkFrame(right_panel, fg_color="#ffffff", corner_radius=0)
        content.pack(fill="both", expand=True)

        header = ctk.CTkFrame(content, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(24, 0))

        ctk.CTkLabel(
            header,
            text="Редактирование сотрудника" if is_edit else "Новый сотрудник",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e1b4b",
        ).pack(anchor="w", pady=(0, 16))

        scroll_frame = ctk.CTkScrollableFrame(
            content,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        def _date_display(value) -> str:
            if not value:
                return ""
            text = str(value)
            if len(text) >= 10 and text[4] == "-":
                try:
                    return datetime.strptime(text[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
                except ValueError:
                    pass
            return text

        fields = [
            ("last_name", "Фамилия", employee_data.get("last_name", "") if is_edit else ""),
            ("first_name", "Имя", employee_data.get("first_name", "") if is_edit else ""),
            ("middle_name", "Отчество", employee_data.get("middle_name", "") if is_edit else ""),
            ("age", "Возраст", str(employee_data.get("age", "")) if is_edit else ""),
            ("phone", "Телефон", employee_data.get("phone", "") if is_edit else ""),
            ("email", "Email", employee_data.get("email", "") if is_edit else ""),
            ("birth_date", "Дата рождения (ДД.ММ.ГГГГ)", _date_display(employee_data.get("birth_date")) if is_edit else ""),
            ("hire_date", "Дата приема (ДД.ММ.ГГГГ)", _date_display(employee_data.get("hire_date")) if is_edit else ""),
        ]
        employee_keys = [key for key, _, _ in fields]

        entries = {}
        for key, label, value in fields:
            ctk.CTkLabel(scroll_frame, text=label, font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
            entry = ctk.CTkEntry(
                scroll_frame,
                width=420,
                height=40,
                corner_radius=8,
                fg_color="#ffffff",
                border_color="#d1d5db"
            )
            entry.pack(fill="x", pady=(0, 0))
            if value:
                entry.insert(0, value)
            entries[key] = entry

        status_label = ctk.CTkLabel(
            scroll_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444"
        )
        status_label.pack(anchor="w", pady=(12, 0))

        def save_employee():
            status_label.configure(text="")
            data = {key: entry.get().strip() for key, entry in entries.items()}
            if not all(data.get(key) for key in employee_keys):
                status_label.configure(text="Заполните все поля")
                return

            try:
                data["age"] = int(data["age"])
            except ValueError:
                status_label.configure(text="Возраст должен быть числом")
                return

            try:
                data["birth_date"] = datetime.strptime(data["birth_date"], "%d.%m.%Y").strftime("%Y-%m-%d")
                data["hire_date"] = datetime.strptime(data["hire_date"], "%d.%m.%Y").strftime("%Y-%m-%d")
            except ValueError:
                status_label.configure(text="Неверный формат даты. Используйте ДД.ММ.ГГГГ")
                return

            payload = {key: data[key] for key in employee_keys}

            if is_edit:
                ok = self.db_client.update_employee(employee_data["id"], **payload)
            else:
                ok = self.db_client.add_employee(
                    **payload,
                    gender_id=1,
                    department_id=1,
                    status_id=1,
                    employment_form_id=1,
                    work_format_id=1,
                    section_id=None,
                )

            if ok:
                messagebox.showinfo("Готово", "Сотрудник сохранен")
                form_win.destroy()
                self._load_employees_data()
            else:
                status_label.configure(text="Не удалось сохранить сотрудника")

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(0, 24))

        ctk.CTkButton(
            btn_frame,
            text="Сохранить",
            command=save_employee,
            width=140,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            btn_frame,
            text="Отмена",
            command=form_win.destroy,
            width=120,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left", padx=(10, 0))

    def _build_users_subtab(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))

        ctk.CTkLabel(header, text="Управление пользователями", font=ctk.CTkFont(size=15, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        self._make_action_button(actions, "Обновить", self._load_users_data, tone="neutral").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Удалить", self._delete_user, tone="danger").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Изменить", self._edit_user, tone="primary").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "+ Добавить", self._add_user, tone="primary", width=120).pack(side="left")

        self._create_users_table(parent)

    def _create_users_table(self, parent):
        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "login", "header": "Логин", "width": 160, "anchor": "w"},
            {"key": "role", "header": "Роль", "width": 120, "anchor": "w"},
            {"key": "status", "header": "Статус", "width": 120, "anchor": "center"},
            {"key": "last_login", "header": "Последний вход", "width": 160, "anchor": "center"},
        ]

        self.users_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
        )
        self.users_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_users_data()

    def _load_users_data(self):
        try:
            query = """
            SELECT u.id, u.login, u.created_at,
                   r.name AS role_name
            FROM users u
            LEFT JOIN roles r ON u.role_id = r.id
            ORDER BY u.id
            """

            self.users_data = self.db_client.execute_query(query)

            table_data = []
            for user in self.users_data:
                created_at = user.get("created_at")
                table_data.append({
                    "id": user.get("id", ""),
                    "login": user.get("login", ""),
                    "role": user.get("role_name", ""),
                    "status": "",
                    "last_login": created_at.strftime("%Y-%m-%d %H:%M") if created_at else "",
                })

            self.users_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading users data: {e}")
            self.users_table.set_data([{
                "id": "Ошибка",
                "login": "Не удалось загрузить данные",
                "role": "",
                "status": "",
                "last_login": "",
            }])

    def _get_selected_user(self) -> Optional[Dict[str, Any]]:
        idx, row_data = self.users_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор пользователя", "Выберите пользователя из списка")
            return None
        try:
            user_id = int(row_data.get("id", 0))
        except (TypeError, ValueError):
            messagebox.showerror("Ошибка", "Неверный ID пользователя")
            return None
        for user in getattr(self, 'users_data', []):
            if user.get('id') == user_id:
                return user
        return None

    def _add_user(self):
        self._open_user_form()

    def _edit_user(self):
        user = self._get_selected_user()
        if user:
            self._open_user_form(user)

    def _delete_user(self):
        user = self._get_selected_user()
        if not user:
            return
        user_id = user.get("id")
        if not messagebox.askyesno("Удаление", "Удалить выбранного пользователя?"):
            return
        if self.db_client.delete_user(user_id):
            messagebox.showinfo("Готово", "Пользователь удален")
            self._load_users_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось удалить пользователя")

    def _open_user_form(self, user_data: Optional[Dict[str, Any]] = None):
        is_edit = user_data is not None
        form_win = ctk.CTkToplevel(self.root)
        form_win.title("Редактирование пользователя" if is_edit else "Добавление пользователя")
        form_win.geometry("700x650")
        form_win.resizable(False, False)
        form_win.configure(fg_color="#ffffff")
        form_win.transient(self.root)
        form_win.grab_set()

        container = ctk.CTkFrame(form_win, fg_color="transparent", corner_radius=0)
        container.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(container, width=200, corner_radius=0, fg_color="#4f46e5")
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)

        left_inner = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(left_inner, text="HR", font=ctk.CTkFont(size=28, weight="bold"), text_color="#ffffff").pack(anchor="w", pady=(60, 0))
        ctk.CTkLabel(left_inner, text="Department", font=ctk.CTkFont(size=12, weight="bold"), text_color="#c7d2fe").pack(anchor="w")

        decor = ctk.CTkCanvas(left_inner, width=50, height=4, bg="#4f46e5", highlightthickness=0, bd=0)
        decor.pack(anchor="w", pady=(20, 20))
        decor.create_rectangle(0, 0, 50, 4, fill="#818cf8", outline="")

        ctk.CTkLabel(left_inner, text="v2.0", font=ctk.CTkFont(size=10), text_color="#818cf8").pack(anchor="w", side="bottom")

        right_panel = ctk.CTkFrame(container, corner_radius=0, fg_color="#ffffff")
        right_panel.pack(side="left", fill="both", expand=True)

        content = ctk.CTkFrame(right_panel, fg_color="#ffffff", corner_radius=0)
        content.pack(fill="both", expand=True)

        header = ctk.CTkFrame(content, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(24, 0))

        ctk.CTkLabel(
            header,
            text="Редактирование пользователя" if is_edit else "Новый пользователь",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e1b4b",
        ).pack(anchor="w", pady=(0, 16))

        scroll_frame = ctk.CTkScrollableFrame(
            content,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.pack(fill="both", expand=True, padx=24, pady=(0, 16))


        full_user_data = None
        if is_edit:
            try:
                query = "SELECT * FROM users WHERE id = %s"
                result = self.db_client.execute_query(query, (user_data.get("id"),))
                if result:
                    full_user_data = result[0]
            except Exception:
                pass


        ctk.CTkLabel(scroll_frame, text="Фамилия", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        last_name_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        last_name_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            last_name_entry.insert(0, full_user_data.get("last_name", ""))

        ctk.CTkLabel(scroll_frame, text="Имя", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        first_name_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        first_name_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            first_name_entry.insert(0, full_user_data.get("first_name", ""))

        ctk.CTkLabel(scroll_frame, text="Отчество", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        middle_name_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        middle_name_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            middle_name_entry.insert(0, full_user_data.get("middle_name", "") or "")

        ctk.CTkLabel(scroll_frame, text="Телефон", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        phone_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        phone_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            phone_entry.insert(0, full_user_data.get("phone", ""))

        ctk.CTkLabel(scroll_frame, text="Email", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        email_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        email_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            email_entry.insert(0, full_user_data.get("email", ""))

        ctk.CTkLabel(scroll_frame, text="Логин", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        login_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db")
        login_entry.pack(fill="x", pady=(0, 0))
        if is_edit and full_user_data:
            login_entry.insert(0, full_user_data.get("login", ""))

        ctk.CTkLabel(scroll_frame, text="Пароль" + (" (оставьте пустым для сохранения текущего)" if is_edit else ""), font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        password_entry = ctk.CTkEntry(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db", show="*")
        password_entry.pack(fill="x", pady=(0, 0))


        ctk.CTkLabel(scroll_frame, text="Роль", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(16, 6))
        role_combo = ctk.CTkComboBox(scroll_frame, width=420, height=40, corner_radius=8, fg_color="#ffffff", border_color="#d1d5db", state="readonly")
        role_combo.pack(fill="x", pady=(0, 0))


        role_options = []
        try:
            roles = self.db_client.get_roles()
            for role in roles:
                role_id = role.get("id", "")
                role_name = role.get("name", "")
                role_options.append(f"{role_id} - {role_name}")
        except Exception:
            pass
        role_combo.configure(values=role_options)


        if is_edit and full_user_data:
            current_role_id = full_user_data.get("role_id")
            for i, opt in enumerate(role_options):
                if opt.startswith(f"{current_role_id} -"):
                    role_combo.set(opt)
                    break
        elif role_options:
            role_combo.set(role_options[0])

        status_label = ctk.CTkLabel(
            scroll_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444"
        )
        status_label.pack(anchor="w", pady=(12, 0))

        def save_user():
            status_label.configure(text="")

            last_name = last_name_entry.get().strip()
            first_name = first_name_entry.get().strip()
            middle_name = middle_name_entry.get().strip()
            phone = phone_entry.get().strip()
            email = email_entry.get().strip()
            login = login_entry.get().strip()
            password = password_entry.get().strip()
            role_selected = role_combo.get()

            if not last_name or not first_name or not login:
                status_label.configure(text="Заполните обязательные поля: Фамилия, Имя, Логин")
                return

            role_id = 2
            if role_selected:
                try:
                    role_id = int(role_selected.split(" - ")[0])
                except (ValueError, IndexError):
                    pass

            if is_edit:

                update_data = {
                    "last_name": last_name,
                    "first_name": first_name,
                    "middle_name": middle_name,
                    "phone": phone,
                    "email": email,
                    "login": login,
                    "role_id": role_id
                }
                user_id = user_data.get("id")
                ok = self.db_client.update_user(user_id, **update_data)
                if ok and password:
                    self.db_client.update_user_password(user_id, password)
                if ok:
                    messagebox.showinfo("Готово", "Пользователь обновлен")
                    form_win.destroy()
                    self._load_users_data()
                else:
                    status_label.configure(text="Не удалось обновить пользователя")
            else:

                if not password:
                    status_label.configure(text="Для нового пользователя требуется пароль")
                    return
                ok = self.db_client.add_user(last_name, first_name, middle_name, phone, email, login, password, role_id)
                if ok:
                    messagebox.showinfo("Готово", "Пользователь добавлен")
                    form_win.destroy()
                    self._load_users_data()
                else:
                    status_label.configure(text="Не удалось добавить пользователя")

        btn_frame = ctk.CTkFrame(content, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(0, 24))

        ctk.CTkButton(
            btn_frame,
            text="Сохранить",
            command=save_user,
            width=140,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side=tk.LEFT, padx=(0, 12))

        ctk.CTkButton(
            btn_frame,
            text="Отмена",
            command=form_win.destroy,
            width=120,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side=tk.LEFT)

    def _build_roles_subtab(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))

        ctk.CTkLabel(header, text="Управление ролями", font=ctk.CTkFont(size=15, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        self._make_action_button(actions, "Обновить", self._load_roles_data, tone="neutral").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Удалить", self._delete_role, tone="danger").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "Изменить", self._edit_role, tone="primary").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(actions, "+ Добавить", self._add_role, tone="primary", width=120).pack(side="left")

        self._create_roles_table(parent)

    def _create_roles_table(self, parent):
        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "name", "header": "Название", "width": 160, "anchor": "w"},
            {"key": "description", "header": "Описание", "width": 220, "anchor": "w"},
            {"key": "permissions", "header": "Права", "width": 220, "anchor": "w"},
        ]

        self.roles_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
        )
        self.roles_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_roles_data()

    def _load_roles_data(self):
        try:
            query = """
            SELECT id, name
            FROM roles
            ORDER BY id
            """

            self.roles_data = self.db_client.execute_query(query)

            table_data = []
            for role in self.roles_data:
                table_data.append({
                    "id": role.get("id", ""),
                    "name": role.get("name", ""),
                    "description": "",
                    "permissions": "",
                })

            self.roles_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading roles data: {e}")
            self.roles_table.set_data([{
                "id": "Ошибка",
                "name": "Не удалось загрузить данные",
                "description": "",
                "permissions": "",
            }])

    def _get_selected_role(self) -> Optional[Dict[str, Any]]:
        idx, row_data = self.roles_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор роли", "Выберите роль из списка")
            return None
        try:
            role_id = int(row_data.get("id", 0))
        except (TypeError, ValueError):
            messagebox.showerror("Ошибка", "Неверный ID роли")
            return None
        for role in getattr(self, 'roles_data', []):
            if role.get('id') == role_id:
                return role
        return None

    def _add_role(self):
        self._open_role_form()

    def _edit_role(self):
        role = self._get_selected_role()
        if role:
            self._open_role_form(role)

    def _delete_role(self):
        role = self._get_selected_role()
        if not role:
            return
        role_id = role.get("id")
        role_name = role.get("name", "")
        if role_name == "админ":
            messagebox.showwarning("Удаление роли", "Нельзя удалить системную роль 'админ'")
            return

        in_use = self.db_client.execute_query("SELECT 1 FROM users WHERE role_id = %s LIMIT 1", (role_id,))
        if in_use:
            messagebox.showwarning("Удаление роли", "Роль используется пользователями и не может быть удалена")
            return

        if not messagebox.askyesno("Удаление роли", f"Удалить роль '{role_name}'?"):
            return

        if self.db_client.delete_role(role_id):
            messagebox.showinfo("Готово", "Роль удалена")
            self._load_roles_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось удалить роль")

    def _open_role_form(self, role_data: Optional[Dict[str, Any]] = None):
        is_edit = role_data is not None
        form_win = ctk.CTkToplevel(self.root)
        form_win.title("Редактирование роли" if is_edit else "Добавление роли")
        form_win.geometry("700x450")
        form_win.resizable(False, False)
        form_win.configure(fg_color="#ffffff")
        form_win.transient(self.root)
        form_win.grab_set()

        container = ctk.CTkFrame(form_win, fg_color="transparent", corner_radius=0)
        container.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(container, width=200, corner_radius=0, fg_color="#4f46e5")
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)

        left_inner = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(left_inner, text="HR", font=ctk.CTkFont(size=28, weight="bold"), text_color="#ffffff").pack(anchor="w", pady=(60, 0))
        ctk.CTkLabel(left_inner, text="Department", font=ctk.CTkFont(size=12, weight="bold"), text_color="#c7d2fe").pack(anchor="w")

        decor = ctk.CTkCanvas(left_inner, width=50, height=4, bg="#4f46e5", highlightthickness=0, bd=0)
        decor.pack(anchor="w", pady=(20, 20))
        decor.create_rectangle(0, 0, 50, 4, fill="#818cf8", outline="")

        ctk.CTkLabel(left_inner, text="v2.0", font=ctk.CTkFont(size=10), text_color="#818cf8").pack(anchor="w", side="bottom")

        right_panel = ctk.CTkFrame(container, corner_radius=0, fg_color="#ffffff")
        right_panel.pack(side="left", fill="both", expand=True)


        content = ctk.CTkFrame(right_panel, fg_color="#ffffff", corner_radius=0)
        content.pack(fill="both", expand=True)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)


        header = ctk.CTkFrame(content, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 0))

        ctk.CTkLabel(
            header,
            text="Редактирование роли" if is_edit else "Новая роль",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e1b4b",
        ).pack(anchor="w", pady=(0, 16))


        scroll_frame = ctk.CTkScrollableFrame(
            content,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.grid(row=0, column=0, sticky="nsew", padx=24, pady=(60, 80))

        ctk.CTkLabel(
            scroll_frame,
            text="Название роли",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#374151"
        ).pack(anchor="w", pady=(16, 6))
        name_entry = ctk.CTkEntry(
            scroll_frame,
            width=420,
            height=40,
            corner_radius=8,
            fg_color="#ffffff",
            border_color="#d1d5db"
        )
        name_entry.pack(fill="x", pady=(0, 16))

        if is_edit:
            name_entry.insert(0, role_data.get("name", ""))

        status_label = ctk.CTkLabel(
            scroll_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#ef4444"
        )
        status_label.pack(anchor="w", pady=(0, 12))


        button_panel = ctk.CTkFrame(content, fg_color="#f9fafb", corner_radius=0, height=70)
        button_panel.grid(row=0, column=0, sticky="sew", padx=0, pady=(0, 0))
        button_panel.grid_propagate(False)
        button_panel.grid_columnconfigure(0, weight=1)

        btn_container = ctk.CTkFrame(button_panel, fg_color="transparent")
        btn_container.grid(row=0, column=0, sticky="e", padx=24, pady=16)

        def save_role():
            status_label.configure(text="")
            name = name_entry.get().strip()
            if not name:
                status_label.configure(text="Введите название роли")
                return

            duplicate = self.db_client.execute_query(
                "SELECT 1 FROM roles WHERE LOWER(name) = LOWER(%s) AND (%s IS NULL OR id <> %s) LIMIT 1",
                (name, role_data["id"] if is_edit else None, role_data["id"] if is_edit else None),
            )
            if duplicate:
                status_label.configure(text="Роль с таким названием уже существует")
                return

            if is_edit:
                if role_data.get("name") == "админ" and name != "админ":
                    status_label.configure(text="Системную роль 'админ' нельзя переименовать")
                    return
                ok = self.db_client.update_role(role_data["id"], name)
            else:
                ok = self.db_client.add_role(name)

            if ok:
                messagebox.showinfo("Готово", "Роль сохранена")
                form_win.destroy()
                self._load_roles_data()
                self._load_users_data()
            else:
                status_label.configure(text="Не удалось сохранить роль")

        ctk.CTkButton(
            btn_container,
            text="Сохранить",
            command=save_role,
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
            command=form_win.destroy,
            width=120,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_RADIUS,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left", padx=(10, 0))

    def _build_requests_subtab(self, parent):

        tab_nav = ctk.CTkFrame(parent, fg_color="transparent")
        tab_nav.pack(fill="x", padx=20, pady=(16, 12))

        self.request_type_buttons = {}
        for key, label in [("registration", "Регистрация"), ("password_recovery", "Восстановление пароля")]:
            btn = ctk.CTkButton(
                tab_nav,
                text=label,
                command=lambda k=key: self._switch_request_type(k),
                height=34,
                font=ctk.CTkFont(size=12, weight="bold"),
                corner_radius=8,
                fg_color="transparent" if key != "registration" else "#4f46e5",
                text_color="#6b7280" if key != "registration" else "#ffffff",
                border_color="#d1d5db",
                border_width=1,
            )
            btn.pack(side="left", padx=(0, CONTROL_GAP))
            self.request_type_buttons[key] = btn


        self.request_frames = {}
        self.request_frames["registration"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)
        self.request_frames["password_recovery"] = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12, border_width=1, border_color=BORDER_COLOR)

        self._build_registration_requests_frame(self.request_frames["registration"])
        self._build_password_recovery_requests_frame(self.request_frames["password_recovery"])


        self._switch_request_type("registration")

    def _switch_request_type(self, request_type):

        for frame in self.request_frames.values():
            frame.pack_forget()


        self.request_frames[request_type].pack(fill="both", expand=True)


        for key, btn in self.request_type_buttons.items():
            if key == request_type:
                btn.configure(fg_color="#4f46e5", text_color="#ffffff", border_color="#4f46e5")
            else:
                btn.configure(fg_color="transparent", text_color="#6b7280", border_color="#d1d5db")

    def _build_registration_requests_frame(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))

        ctk.CTkLabel(
            header,
            text="Заявки на регистрацию",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#1e1b4b",
        ).pack(side="left")

        self._make_action_button(
            header,
            "Обновить",
            self._load_registration_requests_data,
            tone="neutral",
        ).pack(side="right")

        action_row = ctk.CTkFrame(parent, fg_color="transparent")
        action_row.pack(fill="x", padx=20, pady=(0, 8))

        self._make_action_button(action_row, "Принять", self._approve_selected_registration_request, tone="success").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(action_row, "Отклонить", self._reject_selected_registration_request, tone="danger").pack(side="left")

        self._create_registration_requests_table(parent)

    def _build_password_recovery_requests_frame(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))

        ctk.CTkLabel(
            header,
            text="Заявки на восстановление пароля",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#1e1b4b",
        ).pack(side="left")

        self._make_action_button(
            header,
            "Обновить",
            self._load_password_recovery_requests_data,
            tone="neutral",
        ).pack(side="right")

        action_row = ctk.CTkFrame(parent, fg_color="transparent")
        action_row.pack(fill="x", padx=20, pady=(0, 8))

        self._make_action_button(action_row, "Принять", self._approve_selected_password_recovery_request, tone="success").pack(side="left", padx=(0, CONTROL_GAP))
        self._make_action_button(action_row, "Отклонить", self._reject_selected_password_recovery_request, tone="danger").pack(side="left")

        self._create_password_recovery_requests_table(parent)

    def _create_registration_requests_table(self, parent):
        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "full_name", "header": "ФИО", "width": 240, "anchor": "w"},
            {"key": "login", "header": "Логин", "width": 160, "anchor": "w"},
            {"key": "email", "header": "Email", "width": 220, "anchor": "w"},
            {"key": "created_at", "header": "Дата заявки", "width": 180, "anchor": "center"},
        ]

        self.registration_requests_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
        )
        self.registration_requests_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_registration_requests_data()

    def _create_password_recovery_requests_table(self, parent):
        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "login", "header": "Логин", "width": 200, "anchor": "w"},
            {"key": "email", "header": "Email", "width": 250, "anchor": "w"},
            {"key": "created_at", "header": "Дата заявки", "width": 180, "anchor": "center"},
        ]

        self.password_recovery_requests_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
        )
        self.password_recovery_requests_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_password_recovery_requests_data()

    def _load_registration_requests_data(self):
        try:
            self.registration_requests_data = self.db_client.get_pending_registration_requests()

            table_data = []
            for request in self.registration_requests_data:
                created_at = request.get("created_at")
                table_data.append({
                    "id": request.get("id", ""),
                    "full_name": request.get("full_name", ""),
                    "login": request.get("login", ""),
                    "email": request.get("email", ""),
                    "created_at": created_at.strftime("%Y-%m-%d %H:%M") if created_at else "",
                })

            self.registration_requests_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading registration requests: {e}")
            self.registration_requests_table.set_data([{
                "id": "Ошибка",
                "full_name": "Не удалось загрузить данные",
                "login": "",
                "email": "",
                "created_at": "",
            }])

    def _load_password_recovery_requests_data(self):
        try:
            self.password_recovery_requests_data = self.db_client.get_pending_password_recovery_requests()

            table_data = []
            for request in self.password_recovery_requests_data:
                created_at = request.get("created_at")
                table_data.append({
                    "id": request.get("id", ""),
                    "login": request.get("login", ""),
                    "email": request.get("email", ""),
                    "created_at": created_at.strftime("%Y-%m-%d %H:%M") if created_at else "",
                })

            self.password_recovery_requests_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading password recovery requests: {e}")
            self.password_recovery_requests_table.set_data([{
                "id": "Ошибка",
                "login": "Не удалось загрузить данные",
                "email": "",
                "created_at": "",
            }])

    def _get_selected_registration_request_id(self) -> Optional[int]:
        idx, row_data = self.registration_requests_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор заявки", "Выберите заявку из списка")
            return None
        try:
            return int(row_data.get("id", 0))
        except (TypeError, ValueError):
            return None

    def _get_selected_password_recovery_request_id(self) -> Optional[int]:
        idx, row_data = self.password_recovery_requests_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор заявки", "Выберите заявку из списка")
            return None
        try:
            return int(row_data.get("id", 0))
        except (TypeError, ValueError):
            return None

    def _approve_selected_registration_request(self):
        request_id = self._get_selected_registration_request_id()
        if not request_id:
            return
        if not messagebox.askyesno("Подтверждение", "Принять выбранную заявку на регистрацию?"):
            return

        if self.db_client.approve_registration_request(request_id, self.user.id):
            messagebox.showinfo("Готово", "Заявка одобрена, пользователь добавлен в систему")
            self._load_registration_requests_data()
            self._load_users_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось одобрить заявку")

    def _reject_selected_registration_request(self):
        request_id = self._get_selected_registration_request_id()
        if not request_id:
            return
        if not messagebox.askyesno("Подтверждение", "Отклонить выбранную заявку на регистрацию?"):
            return

        if self.db_client.reject_registration_request(request_id, self.user.id):
            messagebox.showinfo("Готово", "Заявка отклонена")
            self._load_registration_requests_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось отклонить заявку")

    def _approve_selected_password_recovery_request(self):
        request_id = self._get_selected_password_recovery_request_id()
        if not request_id:
            return
        if not messagebox.askyesno("Подтверждение", "Принять заявку на восстановление пароля? Пароль пользователя будет изменен."):
            return

        if self.db_client.approve_password_recovery_request(request_id, self.user.id):
            messagebox.showinfo("Готово", "Пароль пользователя успешно изменен")
            self._load_password_recovery_requests_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось изменить пароль")

    def _reject_selected_password_recovery_request(self):
        request_id = self._get_selected_password_recovery_request_id()
        if not request_id:
            return
        if not messagebox.askyesno("Подтверждение", "Отклонить заявку на восстановление пароля?"):
            return

        if self.db_client.reject_password_recovery_request(request_id, self.user.id):
            messagebox.showinfo("Готово", "Заявка отклонена")
            self._load_password_recovery_requests_data()
        else:
            messagebox.showerror("Ошибка", "Не удалось отклонить заявку")

    def _build_profile_tab(self, parent):
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.profile_tab = ProfileTab(
            legacy_frame,
            user=self.user,
            logout_callback=self.logout,
            db_client=self.db_client,
        )

    def _build_distribution_tab(self, parent):
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.distribution_tab = DistributionTab(
            legacy_frame,
            config=self.config
        )

    def _switch_tab(self, tab_name):
        self.current_tab = tab_name

        for frame in self.tab_frames.values():
            frame.pack_forget()

        self.tab_frames[tab_name].pack(fill="both", expand=True)

        for key, btn in self.nav_buttons.items():
            if key == tab_name:
                btn.configure(fg_color="#4338ca", text_color="#ffffff")
            else:
                btn.configure(fg_color="transparent", text_color="#c7d2fe")

        titles = {"main": "Главная", "profile": "Профиль", "distribution": "Распределение"}
        self.page_title.configure(text=titles.get(tab_name, ""))

    def _switch_sub_tab(self, sub_tab_name):
        self.current_sub_tab = sub_tab_name

        for frame in self.sub_tab_frames.values():
            frame.pack_forget()

        self.sub_tab_frames[sub_tab_name].pack(fill="both", expand=True)

        for key, btn in self.sub_nav_buttons.items():
            if key == sub_tab_name:
                btn.configure(fg_color="#4f46e5", text_color="#ffffff", border_color="#4f46e5")
            else:
                btn.configure(fg_color="transparent", text_color="#6b7280", border_color="#d1d5db")


    def _center_window(self) -> None:
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1200 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"1200x700+{x}+{y}")

    def _load_employees(self):
        pass

    def _load_users(self):
        pass

    def _load_roles(self):
        pass

    def _handle_logout(self, event=None):
        """Handle logout request with protection against double dialog."""
        if self._is_logout_dialog_open:
            return
        self._is_logout_dialog_open = True
        self._show_logout_dialog()

    def _show_logout_dialog(self):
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

    def _confirm_logout(self, dialog):
        self._is_logout_dialog_open = False
        dialog.destroy()
        self._cleanup_and_logout()

    def _cleanup_and_logout(self):
        """Cancel all pending after tasks and perform logout."""

        for after_id in self._after_ids:
            try:
                self.root.after_cancel(after_id)
            except Exception:
                pass
        self._after_ids.clear()


        try:
            self.root.withdraw()
        except Exception:
            pass


        try:
            if hasattr(self, 'db_client') and self.db_client:
                self.db_client.disconnect()
        except Exception:
            pass


        if hasattr(self, 'parent_window') and self.parent_window:
            try:
                self.parent_window.logout()
            except Exception as e:
                print(f"Error in parent window logout: {e}")
        else:
            self._perform_logout()

    def _perform_logout(self):
        """Execute logout handler and destroy window."""
        try:
            if hasattr(self, 'logout_handler') and callable(self.logout_handler):
                self.logout_handler()
        except Exception as e:
            print(f"Error in logout handler: {e}")
        try:
            self.root.destroy()
        except Exception:
            pass

    def logout(self):
        """Public logout method - delegates to cleanup."""
        self._cleanup_and_logout()

    def show(self) -> None:
        self.root.deiconify()

    def hide(self) -> None:
        self.root.withdraw()


class AdminWindow:
    def __init__(self, root: tk.Tk, user: User, config):
        self.ctk_root = ctk.CTk()
        self.ctk_root.title(f"HR Department - {user.full_name}")
        self.ctk_root.geometry("1200x700")
        self.ctk_root.resizable(True, True)

        root.withdraw()

        self.modern_admin = AdminWindowModern(self.ctk_root, user, config, parent_window=self)
        self.original_root = root
        self.logout_handler = None

    def show(self):
        self.ctk_root.protocol("WM_DELETE_WINDOW", self.logout)
        self.ctk_root.mainloop()

    def logout(self):
        """Safe logout with proper cleanup."""

        try:
            for after_id in self.ctk_root.tk.call('after', 'info'):
                try:
                    self.ctk_root.after_cancel(after_id)
                except Exception:
                    pass
        except Exception:
            pass


        try:
            self.ctk_root.withdraw()
        except Exception:
            pass


        try:
            if hasattr(self, 'logout_handler') and callable(self.logout_handler):
                self.logout_handler()
        except Exception as e:
            print(f"Error in logout handler: {e}")


        try:
            if hasattr(self, 'ctk_root'):
                self.ctk_root.destroy()
        except Exception:
            pass
