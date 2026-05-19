
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from ui.modern_table import ModernTable
from ui.vacancy_detail_window import VacancyDetailWindow


class VacancyTaskManager:
    

    def __init__(self, root: tk.Tk, db_client, user, notification_manager=None):
        self.root = root
        self.db_client = db_client
        self.user = user
        self.notification_manager = notification_manager
        self.vacancy_tasks_data = []
        self.vacancy_tasks_table = None

    def build_vacancy_tasks_tab(self, parent):
        
        from ui.ui_style_guide import ACCENT_PRIMARY, ACCENT_PRIMARY_DARK, BUTTON_HEIGHT, BUTTON_RADIUS, CONTROL_GAP, PAGE_PAD_X, TABLE_PAD_BOTTOM, DANGER_COLOR, apply_treeview_style

        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=PAGE_PAD_X, pady=(16, 12))

        ctk.CTkLabel(header, text="Задачи от руководителя", font=ctk.CTkFont(size=15, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        ctk.CTkButton(
            actions,
            text="История",
            command=self.show_archived_vacancies,
            width=110,
            height=BUTTON_HEIGHT,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=BUTTON_RADIUS,
            fg_color="#f3f4f6",
            hover_color="#e5e7eb",
            text_color="#6b7280",
        ).pack(side="left", padx=(0, CONTROL_GAP))
        ctk.CTkButton(
            actions,
            text="Обновить",
            command=self.load_vacancy_tasks_data,
            width=110,
            height=BUTTON_HEIGHT,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=BUTTON_RADIUS,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
        ).pack(side="left", padx=(0, CONTROL_GAP))
        ctk.CTkButton(
            actions,
            text="Принять в работу",
            command=self.accept_vacancy_task,
            width=140,
            height=BUTTON_HEIGHT,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=BUTTON_RADIUS,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
        ).pack(side="left")

        self._create_vacancy_tasks_table(parent)

    def _create_vacancy_tasks_table(self, parent):
        """Create the vacancy tasks table."""
        from ui.ui_style_guide import TABLE_PAD_BOTTOM


        table_container = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12)
        table_container.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(1, weight=1)


        title_frame = ctk.CTkFrame(table_container, fg_color="transparent", corner_radius=0)
        title_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 8))
        ctk.CTkLabel(
            title_frame,
            text="Заявки на обработку",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#1e1b4b",
            fg_color="transparent",
        ).pack(side="left")


        columns = [
            {"key": "id", "header": "ID", "width": 50, "anchor": "center"},
            {"key": "title", "header": "Название", "width": 200, "anchor": "w"},
            {"key": "skills", "header": "Навыки", "width": 150, "anchor": "w"},
            {"key": "experience", "header": "Стаж", "width": 100, "anchor": "center"},
            {"key": "status", "header": "Статус", "width": 120, "anchor": "center"},
            {"key": "supervisor_name", "header": "От руководителя", "width": 180, "anchor": "w"},
            {"key": "created_at", "header": "Дата создания", "width": 140, "anchor": "center"},
        ]

        self.vacancy_tasks_table = ModernTable(
            table_container,
            columns=columns,
            row_height=40,
            on_double_click=self._on_vacancy_task_double_click_modern,
        )
        self.vacancy_tasks_table.grid(row=1, column=0, sticky="nsew", padx=16, pady=(8, 16))

        self.load_vacancy_tasks_data()

    def load_vacancy_tasks_data(self):
        
        try:
            self.vacancy_tasks_data = self.db_client.get_my_requests(self.user.id)

            table_data = []
            for request in self.vacancy_tasks_data:
                created_at = request.get("created_at")
                table_data.append({
                    "id": request.get("id", ""),
                    "title": request.get("title", ""),
                    "skills": request.get("skills", ""),
                    "experience": request.get("experience", ""),
                    "status": request.get("status", ""),
                    "supervisor_name": request.get("supervisor_name", ""),
                    "created_at": created_at.strftime("%Y-%m-%d %H:%M") if created_at else "",
                })

            self.vacancy_tasks_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading vacancy tasks: {e}")
            self.vacancy_tasks_table.set_data([{
                "id": "Ошибка",
                "title": "Не удалось загрузить данные",
                "skills": "",
                "experience": "",
                "status": "",
                "supervisor_name": "",
                "created_at": "",
            }])

    def accept_vacancy_task(self):
        
        idx, row_data = self.vacancy_tasks_table.get_selected()
        if idx is None:
            messagebox.showwarning("Выбор задачи", "Выберите задачу из списка")
            return

        try:
            request_id = int(row_data["id"])
        except (TypeError, ValueError):
            messagebox.showerror("Ошибка", "Не удалось получить ID задачи")
            return

        status = row_data["status"]
        if status == "В работе" or status == "Опубликовано":
            messagebox.showinfo("Информация", "Задача уже принята в работу")
            return


        request_data = None
        for req in self.vacancy_tasks_data:
            if req.get('id') == request_id:
                request_data = req
                break

        if messagebox.askyesno("Принять задачу", "Принять эту задачу в работу?"):
            if self.db_client.update_vacancy_request_status(request_id, "В работе", self.user.id):

                if request_data:
                    supervisor_id = request_data.get('supervisor_id')
                    request_title = request_data.get('title', 'Без названия')
                    if supervisor_id:
                        message = f"Заявка на вакансию принята в работу: {request_title}"
                        self.db_client.create_notification(supervisor_id, message)

                messagebox.showinfo("Готово", "Задача принята в работу")
                self.load_vacancy_tasks_data()
                if self.notification_manager:
                    self.notification_manager.update_notification_count()
            else:
                messagebox.showerror("Ошибка", "Не удалось принять задачу")

    def _on_vacancy_task_double_click_modern(self, row_idx: int, row_data: dict) -> None:
        
        try:
            request_id = int(row_data["id"])
        except (TypeError, ValueError):
            return

        request_data = None
        for req in self.vacancy_tasks_data:
            if req.get('id') == request_id:
                request_data = req
                break

        if request_data:
            VacancyDetailWindow(
                self.root,
                request_data=request_data,
                on_accept=self._accept_vacancy_from_detail,
                on_close=self._close_vacancy_from_detail,
                refresh_callback=self.load_vacancy_tasks_data
            )

    def _accept_vacancy_from_detail(self, request_id: int) -> bool:
        
        request_data = None
        for req in self.vacancy_tasks_data:
            if req.get('id') == request_id:
                request_data = req
                break

        if self.db_client.update_vacancy_request_status(request_id, "В работе", self.user.id):
            if request_data:
                supervisor_id = request_data.get('supervisor_id')
                request_title = request_data.get('title', 'Без названия')
                if supervisor_id:
                    message = f"Заявка на вакансию принята в работу: {request_title}"
                    self.db_client.create_notification(supervisor_id, message)
            if self.notification_manager:
                self.notification_manager.update_notification_count()
            return True
        return False

    def _close_vacancy_from_detail(self, request_id: int, manager_note: str) -> bool:
        
        request_data = None
        for req in self.vacancy_tasks_data:
            if req.get('id') == request_id:
                request_data = req
                break

        if self.db_client.update_vacancy_request_status(request_id, "Закрыта", manager_note=manager_note):
            if request_data:
                supervisor_id = request_data.get('supervisor_id')
                request_title = request_data.get('title', 'Без названия')
                if supervisor_id:
                    message = f"Вакансия закрыта: {request_title}"
                    if manager_note:
                        message += f"\nКомментарий: {manager_note}"
                    self.db_client.create_notification(supervisor_id, message)
            if self.notification_manager:
                self.notification_manager.update_notification_count()
            return True
        return False

    def show_archived_vacancies(self):
        
        from ui.ui_style_guide import TABLE_PAD_BOTTOM, apply_treeview_style
        from tkinter import ttk

        dialog = ctk.CTkToplevel(self.root)
        dialog.title("История заявок")
        dialog.geometry("900x600")
        dialog.resizable(True, True)
        dialog.configure(fg_color="#ffffff")
        dialog.transient()
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (900 // 2)
        y = (dialog.winfo_screenheight() // 2) - (600 // 2)
        dialog.geometry(f"900x600+{x}+{y}")


        header = ctk.CTkFrame(dialog, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 12))
        ctk.CTkLabel(header, text="Архив закрытых заявок", font=ctk.CTkFont(size=16, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        ctk.CTkButton(
            actions,
            text="Обновить",
            command=lambda: self._load_archived_data(archived_table),
            width=100,
            height=32,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=8,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
        ).pack(side="left")
        ctk.CTkButton(
            actions,
            text="Закрыть",
            command=dialog.destroy,
            width=100,
            height=32,
            font=ctk.CTkFont(size=11, weight="bold"),
            corner_radius=8,
            fg_color="#f3f4f6",
            hover_color="#e5e7eb",
            text_color="#6b7280",
        ).pack(side="left", padx=(8, 0))


        table_card = ctk.CTkFrame(dialog, fg_color="#ffffff", corner_radius=10, border_width=1, border_color="#e5e7eb")
        table_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 50, "anchor": "center"},
            {"key": "title", "header": "Название", "width": 180, "anchor": "w"},
            {"key": "skills", "header": "Навыки", "width": 120, "anchor": "w"},
            {"key": "experience", "header": "Стаж", "width": 80, "anchor": "center"},
            {"key": "supervisor_name", "header": "От руководителя", "width": 150, "anchor": "w"},
            {"key": "manager_name", "header": "Менеджер", "width": 150, "anchor": "w"},
            {"key": "closed_at", "header": "Дата закрытия", "width": 120, "anchor": "center"},
        ]

        archived_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
            on_double_click=lambda row_idx, row_data: self._on_archived_double_click_modern(row_idx, row_data, archived_table),
        )
        archived_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

        self._load_archived_data(archived_table)

    def _on_archived_double_click_modern(self, row_idx: int, row_data: dict, archived_table) -> None:
        
        try:
            request_id = int(row_data.get("id", 0))
        except (TypeError, ValueError):
            return

        request_data = None
        for req in getattr(self, '_archived_vacancies_data', []):
            if req.get('id') == request_id:
                request_data = req
                break

        if request_data:

            widget = archived_table
            dialog = None
            while widget:
                if isinstance(widget, ctk.CTkToplevel):
                    dialog = widget
                    break
                widget = widget.master

            VacancyDetailWindow(
                dialog or self.root,
                request_data=request_data,
                refresh_callback=None,
                is_archived=True
            )

    def _load_archived_data(self, archived_table):
        
        try:
            self._archived_vacancies_data = self.db_client.get_archived_vacancy_requests(self.user.id)

            table_data = []
            for request in self._archived_vacancies_data:
                closed_at = request.get("closed_at")
                table_data.append({
                    "id": request.get("id", ""),
                    "title": request.get("title", ""),
                    "skills": request.get("skills", ""),
                    "experience": request.get("experience", ""),
                    "supervisor_name": request.get("supervisor_name", ""),
                    "manager_name": request.get("manager_name", ""),
                    "closed_at": closed_at.strftime("%Y-%m-%d %H:%M") if closed_at else "",
                })

            archived_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading archived data: {e}")
            archived_table.set_data([{
                "id": "Ошибка",
                "title": "Не удалось загрузить данные",
                "skills": "",
                "experience": "",
                "supervisor_name": "",
                "manager_name": "",
                "closed_at": "",
            }])
