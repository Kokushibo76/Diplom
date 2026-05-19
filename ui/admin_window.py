from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk, messagebox
import ctypes
from typing import Optional, Dict, Any, List

from app.auth_service import User
from app.db_client import DBClient
from ui.rounded_button import RoundedButton
from ui.styles import apply as apply_styles
from ui.tab_profile import ProfileTab
from ui.tab_distribution import DistributionTab

ACCENT_PRIMARY = "#4f46e5"
ACCENT_PRIMARY_DARK = "#4338ca"
ACCENT_TEXT = "#1e1b4b"
ACCENT_SELECTED_BG = "#e0e7ff"


class AdminWindow:

    def __init__(self, root: tk.Tk, user: User, config):
        self.root = root
        self.user = user
        self.config = config
        self.db_client = DBClient(config.db)
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._drag_enabled = False
        self.employees_data: List[Dict[str, Any]] = []
        self.users_data: List[Dict[str, Any]] = []
        self.roles_data: List[Dict[str, Any]] = []

        self._build_ui()
        self._center_window()
        self._apply_rounded_corners(12)
        self._bind_window_drag()
        self._create_close_button()
        self._create_minimize_handle()
        self._show_in_taskbar()
        self._load_employees()
        self._load_users()
        self._load_roles()

    def _build_ui(self) -> None:
        self.root.title(f"Администратор - {self.user.full_name}")
        self.root.geometry("1200x700")
        self.root.configure(bg="#ffffff")
        self.root.resizable(True, True)
        self.root.overrideredirect(True)

        style = ttk.Style()
        apply_styles(style)

        main_container = ttk.Frame(self.root)
        container = main_container
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 50))

        tabs_row = ttk.Frame(container)
        tabs_row.pack(fill=tk.X, pady=(0, 14))
        tabs_inner = ttk.Frame(tabs_row)
        tabs_inner.pack(anchor="center", pady=(1, 2))

        content = ttk.Frame(container)
        content.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        main_frame = ttk.Frame(content)
        profile_frame = ttk.Frame(content)
        distribution_frame = ttk.Frame(content)

        self._tab_frames = {
            "main": main_frame,
            "profile": profile_frame,
            "distribution": distribution_frame,
        }

        self._tab_buttons: dict[str, RoundedButton] = {}
        self._tab_buttons["main"] = RoundedButton(
            tabs_inner,
            text="ОСНОВНАЯ",
            command=lambda: self._switch_tab("main"),
            width=170,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["main"].pack(side=tk.LEFT, padx=5)

        self._tab_buttons["profile"] = RoundedButton(
            tabs_inner,
            text="ПРОФИЛЬ",
            command=lambda: self._switch_tab("profile"),
            width=170,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._tab_buttons["profile"].pack(side=tk.LEFT, padx=5)

        self._build_main_tab(main_frame)


        self.profile_tab = ProfileTab(
            profile_frame,
            user=self.user,
            logout_callback=self.logout,
            db_client=self.db_client,
        )


        self.distribution_tab = DistributionTab(
            distribution_frame,
            config=self.config
        )

        self._switch_tab("main")

    def _build_main_tab(self, main_frame) -> None:
        ttk.Label(
            main_frame,
            text="Панель администратора",
            font=("Segoe UI", 18, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(0, 20))



        sub_tabs_row = ttk.Frame(main_frame)
        sub_tabs_row.pack(fill=tk.X, pady=(10, 15))
        sub_tabs_inner = ttk.Frame(sub_tabs_row)
        sub_tabs_inner.pack(anchor="center", pady=(1, 2))

        sub_content = ttk.Frame(main_frame)
        sub_content.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        employees_frame = ttk.Frame(sub_content)
        users_frame = ttk.Frame(sub_content)

        self._sub_tab_frames = {
            "employees": employees_frame,
            "users": users_frame,
        }

        self._sub_tab_buttons: dict[str, RoundedButton] = {}
        self._sub_tab_buttons["employees"] = RoundedButton(
            sub_tabs_inner,
            text="СОТРУДНИКИ",
            command=lambda: self._switch_sub_tab("employees"),
            width=170,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._sub_tab_buttons["employees"].pack(side=tk.LEFT, padx=5)

        self._sub_tab_buttons["users"] = RoundedButton(
            sub_tabs_inner,
            text="ПОЛЬЗОВАТЕЛИ",
            command=lambda: self._switch_sub_tab("users"),
            width=170,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        )
        self._sub_tab_buttons["users"].pack(side=tk.LEFT, padx=5)


        self._build_employees_subtab(employees_frame)
        self._build_users_subtab(users_frame)

        self._switch_sub_tab("employees")

    def _center_window(self) -> None:
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1200 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"1200x700+{x}+{y}")

    def show(self) -> None:
        self.root.deiconify()

    def hide(self) -> None:
        self.root.withdraw()

    def _load_employees(self) -> None:
        try:
            if self.db_client.connect():
                self.employees_data = self.db_client.get_employees()
                for item in self.employees_tree.get_children():
                    self.employees_tree.delete(item)

                for employee in self.employees_data:
                    hire_date = employee.get("hire_date", "")
                    if hire_date and isinstance(hire_date, str) and len(hire_date) >= 10:
                        try:
                            from datetime import datetime
                            if hire_date[4] == '-':
                                date_obj = datetime.strptime(hire_date[:10], "%Y-%m-%d")
                                hire_date = date_obj.strftime("%d.%m.%Y")
                        except ValueError:
                            pass

                    self.employees_tree.insert(
                        "", "end",
                        values=(
                            employee.get("id", ""),
                            employee.get("last_name", ""),
                            employee.get("first_name", ""),
                            employee.get("middle_name", ""),
                            employee.get("age", ""),
                            employee.get("email", ""),
                            employee.get("phone", ""),
                            f"Отдел {employee.get('department_id', '')}",
                            hire_date
                        )
                    )

                self.db_client.disconnect()
            else:
                messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки сотрудников: {e}")

    def _add_employee_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить сотрудника")
        dialog.geometry("480x500")
        dialog.resizable(False, False)
        dialog.configure(bg="#ffffff")
        dialog.transient(self.root)
        dialog.grab_set()

        style = ttk.Style()
        apply_styles(style)

        ttk.Label(
            dialog,
            text="Добавление сотрудника",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(20, 20))

        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        fields = {}
        labels = ["Фамилия:", "Имя:", "Отчество:", "Возраст:", "Телефон:", "Email:", "Дата рождения (ДД.ММ.ГГГГ):", "Дата приема (ДД.ММ.ГГГГ):"]
        keys = ["last_name", "first_name", "middle_name", "age", "phone", "email", "birth_date", "hire_date"]

        for i, (label, key) in enumerate(zip(labels, keys)):
            ttk.Label(
                main_frame,
                text=label,
                font=("Segoe UI", 10),
            ).grid(row=i, column=0, padx=(0, 15), pady=8, sticky="w")
            entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10))
            entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
            fields[key] = entry

        main_frame.grid_columnconfigure(1, weight=1)

        def save_employee():
            data = {key: entry.get().strip() for key, entry in fields.items()}
            if not all(data.values()):
                messagebox.showerror("Ошибка", "Заполните все поля")
                return

            try:
                data["age"] = int(data["age"])
            except ValueError:
                messagebox.showerror("Ошибка", "Возраст должен быть числом")
                return

            from datetime import datetime
            try:
                if data["birth_date"]:
                    birth_date = datetime.strptime(data["birth_date"], "%d.%m.%Y")
                    data["birth_date"] = birth_date.strftime("%Y-%m-%d")

                if data["hire_date"]:
                    hire_date = datetime.strptime(data["hire_date"], "%d.%m.%Y")
                    data["hire_date"] = hire_date.strftime("%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты. Используйте формат ДД.ММ.ГГГГ")
                return

            data["gender_id"] = 1
            data["department_id"] = 1
            data["status_id"] = 1
            data["employment_form_id"] = 1
            data["work_format_id"] = 1
            data["section_id"] = None

            try:
                if self.db_client.connect():
                    if self.db_client.add_employee(**data):
                        messagebox.showinfo("Успех", "Сотрудник добавлен")
                        self._load_employees()
                        dialog.destroy()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось добавить сотрудника")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка добавления сотрудника: {e}")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="СОХРАНИТЬ",
            command=save_employee,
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

    def _edit_employee_dialog(self) -> None:
        selected = self.employees_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите сотрудника для редактирования")
            return

        item = self.employees_tree.item(selected[0])
        values = item['values']
        employee_id = values[0]

        dialog = tk.Toplevel(self.root)
        dialog.title("Редактировать сотрудника")
        dialog.geometry("480x500")
        dialog.resizable(False, False)
        dialog.configure(bg="#ffffff")
        dialog.transient(self.root)
        dialog.grab_set()

        style = ttk.Style()
        apply_styles(style)

        ttk.Label(
            dialog,
            text="Редактирование сотрудника",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(20, 20))

        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        fields = {}
        labels = ["Фамилия:", "Имя:", "Отчество:", "Возраст:", "Телефон:", "Email:", "Дата рождения (ДД.ММ.ГГГГ):", "Дата приема (ДД.ММ.ГГГГ):"]
        keys = ["last_name", "first_name", "middle_name", "age", "phone", "email", "birth_date", "hire_date"]

        employee_data = None
        try:
            if self.db_client.connect():
                query = "SELECT * FROM employees WHERE id = %s"
                result = self.db_client.execute_query(query, (employee_id,))
                if result:
                    employee_data = result[0]
                self.db_client.disconnect()
        except Exception:
            pass

        field_mapping = {
            "last_name": values[1],
            "first_name": values[2],
            "middle_name": values[3],
            "age": values[4],
            "email": values[5],
            "phone": values[6],
            "birth_date": "",
            "hire_date": ""
        }

        hire_date = values[8]
        if hire_date and isinstance(hire_date, str) and len(hire_date) >= 10:
            try:
                from datetime import datetime
                if hire_date[4] == '-':
                    date_obj = datetime.strptime(hire_date[:10], "%Y-%m-%d")
                    field_mapping["hire_date"] = date_obj.strftime("%d.%m.%Y")
                else:
                    field_mapping["hire_date"] = hire_date
            except ValueError:
                field_mapping["hire_date"] = hire_date

        if employee_data and employee_data.get("birth_date"):
            birth_date = employee_data["birth_date"]
            if isinstance(birth_date, str) and len(birth_date) >= 10:
                try:
                    from datetime import datetime
                    if birth_date[4] == '-':
                        date_obj = datetime.strptime(birth_date[:10], "%Y-%m-%d")
                        field_mapping["birth_date"] = date_obj.strftime("%d.%m.%Y")
                except ValueError:
                    field_mapping["birth_date"] = birth_date

        for i, (label, key) in enumerate(zip(labels, keys)):
            ttk.Label(
                main_frame,
                text=label,
                font=("Segoe UI", 10),
            ).grid(row=i, column=0, padx=(0, 15), pady=8, sticky="w")
            entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10))
            entry.insert(0, str(field_mapping.get(key, "")))
            entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
            fields[key] = entry

        main_frame.grid_columnconfigure(1, weight=1)

        def update_employee():
            data = {key: entry.get().strip() for key, entry in fields.items()}
            if not all(data.values()):
                messagebox.showerror("Ошибка", "Заполните все поля")
                return

            try:
                data["age"] = int(data["age"])
            except ValueError:
                messagebox.showerror("Ошибка", "Возраст должен быть числом")
                return

            from datetime import datetime
            try:
                if data["birth_date"]:
                    birth_date = datetime.strptime(data["birth_date"], "%d.%m.%Y")
                    data["birth_date"] = birth_date.strftime("%Y-%m-%d")

                if data["hire_date"]:
                    hire_date = datetime.strptime(data["hire_date"], "%d.%m.%Y")
                    data["hire_date"] = hire_date.strftime("%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Ошибка", "Неверный формат даты. Используйте формат ДД.ММ.ГГГГ")
                return

            try:
                if self.db_client.connect():
                    if self.db_client.update_employee(employee_id, **data):
                        messagebox.showinfo("Успех", "Данные сотрудника обновлены")
                        self._load_employees()
                        dialog.destroy()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось обновить данные сотрудника")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка обновления сотрудника: {e}")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="СОХРАНИТЬ",
            command=update_employee,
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

    def _delete_employee(self) -> None:
        selected = self.employees_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите сотрудника для удаления")
            return

        item = self.employees_tree.item(selected[0])
        values = item['values']
        employee_id = values[0]
        employee_name = f"{values[1]} {values[2]} {values[3]}".strip()

        if messagebox.askyesno("Подтверждение", f"Удалить сотрудника {employee_name}?"):
            try:
                if self.db_client.connect():
                    if self.db_client.delete_employee(employee_id):
                        messagebox.showinfo("Успех", "Сотрудник удален")
                        self._load_employees()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось удалить сотрудника")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления сотрудника: {e}")

    def _apply_rounded_corners(self, radius: int) -> None:
        try:
            hwnd = self.root.winfo_id()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius, radius)
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
        except Exception:
            pass

    def _create_close_button(self) -> None:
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

    def _draw_close_button(self) -> None:
        c = self._close_btn
        c.delete("all")
        w = int(c.winfo_width() or c.cget("width"))
        h = int(c.winfo_height() or c.cget("height"))
        c.create_oval(2, 2, w-2, h-2, fill="#ff5757", outline="")
        c.create_line(w*0.3, h*0.3, w*0.7, h*0.7, fill="white", width=2)
        c.create_line(w*0.7, h*0.3, w*0.3, h*0.7, fill="white", width=2)

    def _close_window(self) -> None:
        self.root.destroy()

    def _bind_window_drag(self) -> None:
        self.root.bind("<ButtonPress-1>", self._start_window_drag, add="+")
        self.root.bind("<B1-Motion>", self._on_window_drag, add="+")
        self.root.bind("<ButtonRelease-1>", self._stop_window_drag, add="+")

    def _start_window_drag(self, event) -> None:
        if event.widget in {self._close_btn, self._minimize_handle}:
            return
        self._drag_enabled = True
        self._drag_offset_x = event.x_root - self.root.winfo_x()
        self._drag_offset_y = event.y_root - self.root.winfo_y()

    def _on_window_drag(self, event) -> None:
        if not self._drag_enabled:
            return
        x = event.x_root - self._drag_offset_x
        y = event.y_root - self._drag_offset_y
        self.root.geometry(f"+{x}+{y}")

    def _stop_window_drag(self, event) -> None:
        self._drag_enabled = False

    def _create_minimize_handle(self) -> None:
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

    def _minimize_window(self) -> None:
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.bind("<Map>", self._on_restore_once, add="+")

    def _on_restore_once(self, _event=None) -> None:
        if self.root.state() != "normal":
            return
        self.root.overrideredirect(True)
        self._apply_rounded_corners(12)
        self._raise_overlays()
        self.root.unbind("<Map>")

    def _raise_overlays(self) -> None:
        try:
            self._close_btn.place_configure(relx=1.0, x=-26, y=16, anchor="ne")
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
                    disabled_border_color="#e2e8e6",
                    text_color="#ffffff",
                )
            else:
                button.set_state(tk.NORMAL)
                button.set_palette(
                    border_color="#e2e8e6",
                )

    def _switch_sub_tab(self, sub_tab_key: str) -> None:
        for key, frame in self._sub_tab_frames.items():
            if key == sub_tab_key:
                frame.pack(fill=tk.BOTH, expand=True)
            else:
                frame.pack_forget()
        for key, button in self._sub_tab_buttons.items():
            if key == sub_tab_key:
                button.set_state(tk.DISABLED)
                button.set_palette(
                    disabled_color=ACCENT_PRIMARY,
                    disabled_border_color="#e2e8e6",
                    text_color="#ffffff",
                )
            else:
                button.set_state(tk.NORMAL)
                button.set_palette(
                    border_color="#e2e8e6",
                )

    def logout(self) -> None:
        self.root.destroy()

    def _show_in_taskbar(self, show: bool = True) -> None:
        if sys.platform != "win32":
            return
        try:
            self.root.update_idletasks()
            hwnd = self.root.winfo_id()
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080

            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            if show:
                style = (style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            else:
                style = (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        except Exception:
            pass

    def _load_users(self) -> None:
        try:
            if self.db_client.connect():
                self.users_data = self.db_client.get_users()
                for item in self.users_tree.get_children():
                    self.users_tree.delete(item)

                for user in self.users_data:
                    created_at = user.get("created_at", "")
                    if created_at and isinstance(created_at, str) and len(created_at) >= 10:
                        try:
                            from datetime import datetime
                            if created_at[4] == '-':
                                date_obj = datetime.strptime(created_at[:10], "%Y-%m-%d")
                                created_at = date_obj.strftime("%d.%m.%Y")
                        except ValueError:
                            pass

                    self.users_tree.insert(
                        "", "end",
                        values=(
                            user.get("id", ""),
                            user.get("last_name", ""),
                            user.get("first_name", ""),
                            user.get("middle_name", ""),
                            user.get("phone", ""),
                            user.get("email", ""),
                            user.get("login", ""),
                            user.get("role_name", ""),
                            created_at
                        )
                    )

                self.db_client.disconnect()
            else:
                messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки пользователей: {e}")

    def _load_roles(self) -> None:
        try:
            if self.db_client.connect():
                self.roles_data = self.db_client.get_roles()
                self.db_client.disconnect()
            else:
                messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка загрузки ролей: {e}")

    def _add_user_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить пользователя")
        dialog.geometry("450x550")
        dialog.resizable(False, False)
        dialog.configure(bg="#ffffff")
        dialog.transient(self.root)
        dialog.grab_set()

        style = ttk.Style()
        apply_styles(style)

        ttk.Label(
            dialog,
            text="Добавление пользователя",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(20, 20))

        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        fields = {}
        labels = ["Фамилия:", "Имя:", "Отчество:", "Телефон:", "Email:", "Логин:", "Пароль:", "Роль:"]
        keys = ["last_name", "first_name", "middle_name", "phone", "email", "login", "password", "role_id"]

        for i, (label, key) in enumerate(zip(labels, keys)):
            ttk.Label(
                main_frame,
                text=label,
                font=("Segoe UI", 10),
            ).grid(row=i, column=0, padx=(0, 15), pady=8, sticky="w")

            if key == "role_id":
                combo = ttk.Combobox(main_frame, width=32, font=("Segoe UI", 10), state="readonly")
                role_options = [(str(role.get("id", "")), role.get("name", "")) for role in self.roles_data]
                combo["values"] = [f"{id} - {name}" for id, name in role_options]
                if role_options:
                    combo.current(0)
                combo.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = combo
            elif key == "password":
                entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10), show="*")
                entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = entry
            else:
                entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10))
                entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = entry

        main_frame.grid_columnconfigure(1, weight=1)

        def save_user():
            data = {}
            for key, field in fields.items():
                if key == "role_id":
                    selected = field.get()
                    if selected:
                        data[key] = int(selected.split(" - ")[0])
                    else:
                        data[key] = 2
                else:
                    data[key] = field.get().strip()

            if not all(data.values()):
                messagebox.showerror("Ошибка", "Заполните все поля")
                return

            try:
                if self.db_client.connect():
                    if self.db_client.add_user(**data):
                        messagebox.showinfo("Успех", "Пользователь добавлен")
                        self._load_users()
                        dialog.destroy()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось добавить пользователя")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка добавления пользователя: {e}")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="СОХРАНИТЬ",
            command=save_user,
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

    def _edit_user_dialog(self) -> None:
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите пользователя для редактирования")
            return

        item = self.users_tree.item(selected[0])
        values = item['values']
        user_id = values[0]

        dialog = tk.Toplevel(self.root)
        dialog.title("Редактировать пользователя")
        dialog.geometry("450x520")
        dialog.resizable(False, False)
        dialog.configure(bg="#ffffff")
        dialog.transient(self.root)
        dialog.grab_set()

        style = ttk.Style()
        apply_styles(style)

        ttk.Label(
            dialog,
            text="Редактирование пользователя",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(20, 20))

        main_frame = ttk.Frame(dialog)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 20))

        fields = {}
        labels = ["Фамилия:", "Имя:", "Отчество:", "Телефон:", "Email:", "Логин:", "Новый пароль:", "Роль:"]
        keys = ["last_name", "first_name", "middle_name", "phone", "email", "login", "password", "role_id"]

        user_data = None
        try:
            if self.db_client.connect():
                query = "SELECT * FROM users WHERE id = %s"
                result = self.db_client.execute_query(query, (user_id,))
                if result:
                    user_data = result[0]
                self.db_client.disconnect()
        except Exception:
            pass

        field_mapping = {
            "last_name": values[1],
            "first_name": values[2],
            "middle_name": values[3],
            "phone": values[4],
            "email": values[5],
            "login": values[6],
            "password": "",
            "role_id": ""
        }

        if user_data:
            field_mapping["role_id"] = user_data.get("role_id", "")

        for i, (label, key) in enumerate(zip(labels, keys)):
            ttk.Label(
                main_frame,
                text=label,
                font=("Segoe UI", 10),
            ).grid(row=i, column=0, padx=(0, 15), pady=8, sticky="w")

            if key == "role_id":
                combo = ttk.Combobox(main_frame, width=32, font=("Segoe UI", 10), state="readonly")
                role_options = [(str(role.get("id", "")), role.get("name", "")) for role in self.roles_data]
                combo["values"] = [f"{id} - {name}" for id, name in role_options]

                for idx, (id, name) in enumerate(role_options):
                    if str(id) == str(field_mapping.get(key, "")):
                        combo.current(idx)
                        break

                combo.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = combo
            elif key == "password":
                entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10), show="*")
                entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = entry
            else:
                entry = ttk.Entry(main_frame, width=35, font=("Segoe UI", 10))
                entry.insert(0, str(field_mapping.get(key, "")))
                entry.grid(row=i, column=1, padx=0, pady=8, sticky="ew")
                fields[key] = entry

        main_frame.grid_columnconfigure(1, weight=1)

        def update_user():
            data = {}
            for key, field in fields.items():
                if key == "role_id":
                    selected = field.get()
                    if selected:
                        data[key] = int(selected.split(" - ")[0])
                    else:
                        data[key] = 2
                else:
                    data[key] = field.get().strip()

            if not data["last_name"] or not data["first_name"] or not data["login"]:
                messagebox.showerror("Ошибка", "Заполните обязательные поля (Фамилия, Имя, Логин)")
                return

            try:
                if self.db_client.connect():
                    update_data = {
                        "last_name": data["last_name"],
                        "first_name": data["first_name"],
                        "middle_name": data["middle_name"],
                        "phone": data["phone"],
                        "email": data["email"],
                        "login": data["login"],
                        "role_id": data["role_id"]
                    }

                    if self.db_client.update_user(user_id, **update_data):
                        if data["password"]:
                            self.db_client.update_user_password(user_id, data["password"])

                        messagebox.showinfo("Успех", "Данные пользователя обновлены")
                        self._load_users()
                        dialog.destroy()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось обновить данные пользователя")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка обновления пользователя: {e}")

        button_frame = ttk.Frame(dialog)
        button_frame.pack(pady=(0, 20))

        RoundedButton(
            button_frame,
            text="СОХРАНИТЬ",
            command=update_user,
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

    def _delete_user(self) -> None:
        selected = self.users_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите пользователя для удаления")
            return

        item = self.users_tree.item(selected[0])
        values = item['values']
        user_id = values[0]
        user_name = f"{values[1]} {values[2]} {values[3]}".strip()

        if messagebox.askyesno("Подтверждение", f"Удалить пользователя {user_name}?"):
            try:
                if self.db_client.connect():
                    if self.db_client.delete_user(user_id):
                        messagebox.showinfo("Успех", "Пользователь удален")
                        self._load_users()
                    else:
                        messagebox.showerror("Ошибка", "Не удалось удалить пользователя")
                    self.db_client.disconnect()
                else:
                    messagebox.showerror("Ошибка", "Не удалось подключиться к базе данных")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка удаления пользователя: {e}")

    def _build_employees_subtab(self, employees_frame) -> None:
        ttk.Label(
            employees_frame,
            text="Сотрудники",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(10, 10))

        buttons_frame = ttk.Frame(employees_frame)
        buttons_frame.pack(fill=tk.X, pady=(0, 15))

        RoundedButton(
            buttons_frame,
            text="ОБНОВИТЬ",
            command=self._load_employees,
            width=120,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="ДОБАВИТЬ",
            command=self._add_employee_dialog,
            width=120,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="РЕДАКТИРОВАТЬ",
            command=self._edit_employee_dialog,
            width=140,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="УДАЛИТЬ",
            command=self._delete_employee,
            width=100,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        table_frame = ttk.Frame(employees_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

        tree_frame = ttk.Frame(table_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        self.employees_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "last_name", "first_name", "middle_name", "age", "email", "phone", "department", "hire_date"),
            show="headings",
            height=12
        )
        self.employees_tree.heading("id", text="ID")
        self.employees_tree.heading("last_name", text="Фамилия")
        self.employees_tree.heading("first_name", text="Имя")
        self.employees_tree.heading("middle_name", text="Отчество")
        self.employees_tree.heading("age", text="Возраст")
        self.employees_tree.heading("email", text="Email")
        self.employees_tree.heading("phone", text="Телефон")
        self.employees_tree.heading("department", text="Отдел")
        self.employees_tree.heading("hire_date", text="Дата приема")

        self.employees_tree.column("id", width=40, minwidth=30)
        self.employees_tree.column("last_name", width=100, minwidth=80)
        self.employees_tree.column("first_name", width=90, minwidth=70)
        self.employees_tree.column("middle_name", width=110, minwidth=80)
        self.employees_tree.column("age", width=70, minwidth=50)
        self.employees_tree.column("email", width=150, minwidth=120)
        self.employees_tree.column("phone", width=120, minwidth=80)
        self.employees_tree.column("department", width=100, minwidth=80)
        self.employees_tree.column("hire_date", width=100, minwidth=80)

        style = ttk.Style()
        style.configure(
            "Employees.Treeview.Heading",
            background="#f0f2f5",
            foreground=ACCENT_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat"
        )
        style.configure(
            "Employees.Treeview",
            background="#ffffff",
            foreground=ACCENT_TEXT,
            fieldbackground="#ffffff",
            bordercolor="#e2e8e6",
            font=("Segoe UI", 9),
            rowheight=25
        )
        style.map(
            "Employees.Treeview",
            background=[("selected", ACCENT_SELECTED_BG)],
            foreground=[("selected", ACCENT_PRIMARY_DARK)]
        )

        self.employees_tree.configure(style="Employees.Treeview")

        v_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.employees_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.employees_tree.xview)
        self.employees_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        self.employees_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)

    def _build_users_subtab(self, users_frame) -> None:
        ttk.Label(
            users_frame,
            text="Пользователи",
            font=("Segoe UI", 14, "bold"),
            foreground=ACCENT_PRIMARY,
        ).pack(pady=(10, 10))

        buttons_frame = ttk.Frame(users_frame)
        buttons_frame.pack(fill=tk.X, pady=(0, 15))

        RoundedButton(
            buttons_frame,
            text="ОБНОВИТЬ",
            command=self._load_users,
            width=120,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="ДОБАВИТЬ",
            command=self._add_user_dialog,
            width=120,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="РЕДАКТИРОВАТЬ",
            command=self._edit_user_dialog,
            width=140,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        RoundedButton(
            buttons_frame,
            text="УДАЛИТЬ",
            command=self._delete_user,
            width=100,
            height=36,
            radius=12,
            border_color="#e2e8e6",
            border_width=1,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=5)

        table_frame = ttk.Frame(users_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))

        tree_frame = ttk.Frame(table_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        self.users_tree = ttk.Treeview(
            tree_frame,
            columns=("id", "last_name", "first_name", "middle_name", "phone", "email", "login", "role_name", "created_at"),
            show="headings",
            height=12
        )
        self.users_tree.heading("id", text="ID")
        self.users_tree.heading("last_name", text="Фамилия")
        self.users_tree.heading("first_name", text="Имя")
        self.users_tree.heading("middle_name", text="Отчество")
        self.users_tree.heading("phone", text="Телефон")
        self.users_tree.heading("email", text="Email")
        self.users_tree.heading("login", text="Логин")
        self.users_tree.heading("role_name", text="Роль")
        self.users_tree.heading("created_at", text="Создан")

        self.users_tree.column("id", width=40, minwidth=30)
        self.users_tree.column("last_name", width=100, minwidth=80)
        self.users_tree.column("first_name", width=90, minwidth=70)
        self.users_tree.column("middle_name", width=110, minwidth=80)
        self.users_tree.column("phone", width=120, minwidth=80)
        self.users_tree.column("email", width=150, minwidth=120)
        self.users_tree.column("login", width=100, minwidth=80)
        self.users_tree.column("role_name", width=100, minwidth=80)
        self.users_tree.column("created_at", width=100, minwidth=80)

        style = ttk.Style()
        style.configure(
            "Users.Treeview.Heading",
            background="#f0f2f5",
            foreground=ACCENT_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat"
        )
        style.configure(
            "Users.Treeview",
            background="#ffffff",
            foreground=ACCENT_TEXT,
            fieldbackground="#ffffff",
            bordercolor="#e2e8e6",
            font=("Segoe UI", 9),
            rowheight=25
        )
        style.map(
            "Users.Treeview",
            background=[("selected", ACCENT_SELECTED_BG)],
            foreground=[("selected", ACCENT_PRIMARY_DARK)]
        )

        self.users_tree.configure(style="Users.Treeview")

        v_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.users_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.users_tree.xview)
        self.users_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        self.users_tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
