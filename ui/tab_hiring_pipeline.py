from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from typing import Optional, Dict, Any, List
import customtkinter as ctk
import os
import json
import subprocess
import platform

from ui.rounded_button import RoundedButton
from ui.modern_table import ModernTable
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    BORDER_COLOR,
    BUTTON_HEIGHT,
    BUTTON_RADIUS,
    CARD_BG,
    CONTROL_GAP,
    FONT_BUTTON,
    FONT_PAGE_TITLE,
    PAGE_PAD_X,
    PAGE_PAD_Y,
    SECTION_PAD_X,
    SECTION_PAD_Y,
    SURFACE_BG,
    TABLE_PAD_BOTTOM,
    apply_treeview_style,
)


class HiringPipelineTab:

    def __init__(
        self,
        parent: tk.Widget,
        db_client,
        user_id: int,
        is_supervisor: bool = False,
        on_notification_refresh: Optional[callable] = None,
    ):
        self.db_client = db_client
        self.user_id = user_id
        self.is_supervisor = is_supervisor
        self.on_notification_refresh = on_notification_refresh
        self.candidates_data = []
        self.pipeline_data = []
        self.candidates_sort_column = None
        self.candidates_sort_reverse = False
        self.pipeline_sort_column = None
        self.pipeline_sort_reverse = False
        self._build(parent)

        if not self.is_supervisor:
            self._load_candidates()
        self._load_pipeline()

    def _build(self, parent: tk.Widget) -> None:
        style = ttk.Style()
        apply_treeview_style(style)
        style.configure("TNotebook", background="#ffffff")
        style.configure("TNotebook.Tab", background="#f0f0f0", padding=[10, 5])
        style.map("TNotebook.Tab", background=[("selected", "#ffffff"), ("active", "#e8e8e8")])
        container = tk.Frame(parent, bg=SURFACE_BG)
        container.pack(fill=tk.BOTH, expand=True)

        shell = tk.Frame(container, bg=SURFACE_BG)
        shell.pack(fill=tk.BOTH, expand=True, padx=PAGE_PAD_X, pady=PAGE_PAD_Y)


        title = tk.Label(
            shell,
            text="Воронка найма",
            font=FONT_PAGE_TITLE,
            bg=SURFACE_BG,
            fg=ACCENT_PRIMARY_DARK,
        )
        title.pack(anchor=tk.W, pady=(4, 18))


        if self.is_supervisor:

            self._build_pipeline_tab(shell)
        else:

            self.notebook = ttk.Notebook(shell)
            self.notebook.pack(fill=tk.BOTH, expand=True)


            self.candidates_frame = tk.Frame(self.notebook, bg=CARD_BG)
            self.notebook.add(self.candidates_frame, text="Кандидаты с HH.ru")
            self._build_candidates_tab(self.candidates_frame)


            self.pipeline_frame = tk.Frame(self.notebook, bg=CARD_BG)
            self.notebook.add(self.pipeline_frame, text="Воронка найма")
            self._build_pipeline_tab(self.pipeline_frame)

    def _build_candidates_tab(self, parent: tk.Widget) -> None:
        

        controls_frame = tk.Frame(parent, bg=CARD_BG)
        controls_frame.pack(fill=tk.X, padx=SECTION_PAD_X, pady=SECTION_PAD_Y)

        RoundedButton(
            controls_frame,
            text="ОБНОВИТЬ",
            command=self._load_candidates,
            width=120,
            height=BUTTON_HEIGHT,
            radius=BUTTON_RADIUS,
            border_color=BORDER_COLOR,
            border_width=1,
            font=FONT_BUTTON,
        ).pack(side=tk.LEFT, padx=(0, CONTROL_GAP))

        self.add_to_pipeline_btn = RoundedButton(
            controls_frame,
            text="ДОБАВИТЬ В ВОРОНКУ",
            command=self._add_selected_to_pipeline,
            width=160,
            height=BUTTON_HEIGHT,
            radius=BUTTON_RADIUS,
            bg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            border_color=ACCENT_PRIMARY,
            border_width=1,
            font=FONT_BUTTON,
        )
        self.add_to_pipeline_btn.pack(side=tk.LEFT)


        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill=tk.BOTH, expand=True, padx=SECTION_PAD_X, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 50, "anchor": "center"},
            {"key": "candidate", "header": "Кандидат", "width": 180, "anchor": "w"},
            {"key": "vacancy", "header": "Вакансия", "width": 200, "anchor": "w"},
            {"key": "city", "header": "Город", "width": 120, "anchor": "w"},
            {"key": "age", "header": "Возраст", "width": 70, "anchor": "center"},
            {"key": "education", "header": "Образование", "width": 150, "anchor": "w"},
            {"key": "actions", "header": "Действия", "width": 120, "anchor": "center"},
        ]

        self.candidates_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
            on_double_click=self._on_candidates_double_click_modern,
        )
        self.candidates_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

    def _build_pipeline_tab(self, parent: tk.Widget) -> None:
        

        controls_frame = tk.Frame(parent, bg=CARD_BG)
        controls_frame.pack(fill=tk.X, padx=SECTION_PAD_X, pady=SECTION_PAD_Y)

        RoundedButton(
            controls_frame,
            text="ОБНОВИТЬ",
            command=self._load_pipeline,
            width=120,
            height=BUTTON_HEIGHT,
            radius=BUTTON_RADIUS,
            border_color=BORDER_COLOR,
            border_width=1,
            font=FONT_BUTTON,
        ).pack(side=tk.LEFT)


        table_card = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=10, border_width=1, border_color=BORDER_COLOR)
        table_card.pack(fill=tk.BOTH, expand=True, padx=SECTION_PAD_X, pady=(0, TABLE_PAD_BOTTOM))
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)

        columns = [
            {"key": "id", "header": "ID", "width": 50, "anchor": "center"},
            {"key": "candidate", "header": "Кандидат", "width": 180, "anchor": "w"},
            {"key": "vacancy", "header": "Вакансия", "width": 200, "anchor": "w"},
            {"key": "stage", "header": "Этап", "width": 120, "anchor": "center"},
            {"key": "manager", "header": "Менеджер", "width": 150, "anchor": "w"},
            {"key": "updated", "header": "Обновлено", "width": 130, "anchor": "w"},
            {"key": "actions", "header": "Действия", "width": 120, "anchor": "center"},
        ]

        self.pipeline_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#f0f2f5",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=32,
            fg_color="#ffffff",
            on_double_click=self._on_pipeline_double_click_modern,
        )
        self.pipeline_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

    def _load_candidates(self) -> None:
        
        try:
            query = """
            SELECT id, first_name, last_name, middle_name, title, city, age, education
            FROM consideration_vacancies
            ORDER BY id DESC
            """
            candidates = self.db_client.execute_query(query)


            self.candidates_data = candidates or []


            if self.candidates_sort_column:
                self._sort_candidates(self.candidates_sort_column, False)
            else:
                self._refresh_candidates_table()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить кандидатов: {e}")

    def _refresh_candidates_table(self) -> None:
        
        table_data = []
        for row in self.candidates_data:
            candidate_name = f"{row['last_name']} {row['first_name']}"
            if row.get('middle_name'):
                candidate_name += f" {row['middle_name']}"

            table_data.append({
                "id": row['id'],
                "candidate": candidate_name,
                "vacancy": row['title'],
                "city": row.get('city', ''),
                "age": row.get('age', ''),
                "education": row.get('education', ''),
                "actions": "Добавить в воронку",
                "_vacancy_id": row['id'],
            })

        self.candidates_table.set_data(table_data)

    def _sort_candidates(self, column: str, refresh: bool = True) -> None:
        
        if self.candidates_sort_column == column:
            self.candidates_sort_reverse = not self.candidates_sort_reverse
        else:
            self.candidates_sort_column = column
            self.candidates_sort_reverse = False


        reverse = self.candidates_sort_reverse

        def safe_str(value):
            return str(value) if value is not None else ""

        if column == "id":
            self.candidates_data.sort(key=lambda x: x.get('id', 0) or 0, reverse=reverse)
        elif column == "candidate":
            self.candidates_data.sort(key=lambda x: safe_str(f"{x.get('last_name', '')} {x.get('first_name', '')}"), reverse=reverse)
        elif column == "vacancy":
            self.candidates_data.sort(key=lambda x: safe_str(x.get('title', '')), reverse=reverse)
        elif column == "city":
            self.candidates_data.sort(key=lambda x: safe_str(x.get('city', '')), reverse=reverse)
        elif column == "age":
            self.candidates_data.sort(key=lambda x: x.get('age', 0) or 0, reverse=reverse)
        elif column == "education":
            self.candidates_data.sort(key=lambda x: safe_str(x.get('education', '')), reverse=reverse)

        if refresh:
            self._refresh_candidates_table()

    def _load_pipeline(self) -> None:
        
        try:

            self.db_client.ensure_pipeline_tables()


            pipeline_data = self.db_client.get_hiring_pipeline_by_manager(
                self.user_id,
                self.is_supervisor
            )


            self.pipeline_data = pipeline_data or []


            if self.pipeline_sort_column:
                self._sort_pipeline(self.pipeline_sort_column, False)
            else:
                self._refresh_pipeline_table()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить воронку: {e}")

    def _refresh_pipeline_table(self) -> None:
        
        table_data = []
        for row in self.pipeline_data:
            candidate_name = f"{row['last_name']} {row['first_name']}"
            if row.get('middle_name'):
                candidate_name += f" {row['middle_name']}"

            manager_name = f"{row.get('manager_last_name', '')} {row.get('manager_first_name', '')}"

            updated_str = ""
            if row.get('updated_at'):
                try:
                    dt = datetime.fromisoformat(str(row['updated_at']).replace('T', ' '))
                    updated_str = dt.strftime("%d.%m.%Y %H:%M")
                except:
                    updated_str = str(row['updated_at'])

            table_data.append({
                "id": row['id'],
                "candidate": candidate_name,
                "vacancy": row['vacancy_title'],
                "stage": row['stage_name'],
                "manager": manager_name,
                "updated": updated_str,
                "actions": "Изменить этап",
                "_pipeline_id": row['id'],
            })

        self.pipeline_table.set_data(table_data)

    def _sort_pipeline(self, column: str, refresh: bool = True) -> None:
        
        if self.pipeline_sort_column == column:
            self.pipeline_sort_reverse = not self.pipeline_sort_reverse
        else:
            self.pipeline_sort_column = column
            self.pipeline_sort_reverse = False


        reverse = self.pipeline_sort_reverse

        def safe_str(value):
            return str(value) if value is not None else ""

        if column == "id":
            self.pipeline_data.sort(key=lambda x: x.get('id', 0) or 0, reverse=reverse)
        elif column == "candidate":
            self.pipeline_data.sort(key=lambda x: safe_str(f"{x.get('last_name', '')} {x.get('first_name', '')}"), reverse=reverse)
        elif column == "vacancy":
            self.pipeline_data.sort(key=lambda x: safe_str(x.get('vacancy_title', '')), reverse=reverse)
        elif column == "stage":
            self.pipeline_data.sort(key=lambda x: safe_str(x.get('stage_name', '')), reverse=reverse)
        elif column == "manager":
            self.pipeline_data.sort(key=lambda x: safe_str(f"{x.get('manager_last_name', '')} {x.get('manager_first_name', '')}"), reverse=reverse)
        elif column == "updated":
            self.pipeline_data.sort(key=lambda x: safe_str(x.get('updated_at', '')), reverse=reverse)

        if refresh:
            self._refresh_pipeline_table()

    def _on_candidates_double_click_modern(self, row_idx: int, row_data: dict) -> None:
        
        vacancy_id = row_data.get("_vacancy_id")
        if vacancy_id:
            self._add_to_pipeline(vacancy_id)

    def _add_selected_to_pipeline(self) -> None:
        
        idx, row_data = self.candidates_table.get_selected()
        if idx is None:
            messagebox.showwarning("Предупреждение", "Выберите кандидата")
            return

        vacancy_id = row_data.get("_vacancy_id")
        if vacancy_id:
            self._add_to_pipeline(vacancy_id)

    def _add_to_pipeline(self, vacancy_id: int) -> None:
        
        try:

            check_query = """
            SELECT id FROM hiring_pipeline
            WHERE vacancy_id = %s
            LIMIT 1
            """
            existing = self.db_client.execute_query(check_query, (vacancy_id,))

            if existing:
                messagebox.showwarning("Предупреждение", "Кандидат уже добавлен в воронку")
                return

            pipeline_id = self.db_client.add_to_hiring_pipeline(
                vacancy_id=vacancy_id,
                manager_id=self.user_id,
                stage_id=1,
            )

            if pipeline_id:
                messagebox.showinfo("Успех", "Кандидат добавлен в воронку")
                self._load_pipeline()
            else:
                messagebox.showerror("Ошибка", "Не удалось добавить кандидата")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при добавлении: {e}")

    def _on_pipeline_double_click_modern(self, row_idx: int, row_data: dict) -> None:
        
        pipeline_id = row_data.get("_pipeline_id")
        if pipeline_id:
            self._change_stage(pipeline_id)

    def _change_stage(self, pipeline_id: int) -> None:
        
        try:
            stages = self.db_client.get_pipeline_stages()
            print(f"[DEBUG UI] Stages loaded: {[(s['id'], s['name']) for s in stages]}")
            if not stages:
                messagebox.showerror("Ошибка", "Этапы не найдены")
                return

            dialog = ctk.CTkToplevel()
            dialog.title("Изменить этап")
            dialog.geometry("520x500")
            dialog.resizable(False, False)
            dialog.configure(fg_color="#ffffff")
            dialog.transient()
            dialog.grab_set()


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
                text="Изменить этап кандидата",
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


            ctk.CTkLabel(
                scroll_frame,
                text="Новый этап",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#374151"
            ).pack(anchor="w", pady=(16, 4))

            stage_values = [s['name'] for s in stages]
            stage_menu = ctk.CTkOptionMenu(
                scroll_frame,
                values=stage_values,
                height=38,
                corner_radius=8,
                fg_color="#ffffff",
                button_color="#e5e7eb",
                button_hover_color="#d1d5db",
                text_color="#374151"
            )
            stage_menu.pack(fill="x", pady=(0, 0))
            if stage_values:
                stage_menu.set(stage_values[0])


            ctk.CTkLabel(
                scroll_frame,
                text="Дата найма (для этапа 'Нанят')",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#374151"
            ).pack(anchor="w", pady=(16, 4))

            hire_date_entry = ctk.CTkEntry(
                scroll_frame,
                height=38,
                corner_radius=8,
                fg_color="#ffffff",
                border_color="#d1d5db",
                text_color="#374151"
            )
            hire_date_entry.pack(fill="x", pady=(0, 0))
            hire_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))


            ctk.CTkLabel(
                scroll_frame,
                text="Отдел (для этапа 'Нанят')",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#374151"
            ).pack(anchor="w", pady=(16, 4))

            dept_query = "SELECT id, name FROM department ORDER BY name"
            departments = self.db_client.execute_query(dept_query)
            dept_values = [f"{d['id']} - {d['name']}" for d in departments or []]
            dept_map = {v: d['id'] for d in departments or [] for v in [f"{d['id']} - {d['name']}"]}

            dept_menu = ctk.CTkOptionMenu(
                scroll_frame,
                values=dept_values if dept_values else ["Нет отделов"],
                height=38,
                corner_radius=8,
                fg_color="#ffffff",
                button_color="#e5e7eb",
                button_hover_color="#d1d5db",
                text_color="#374151"
            )
            dept_menu.pack(fill="x", pady=(0, 0))
            if dept_values:
                dept_menu.set(dept_values[0])


            ctk.CTkLabel(
                scroll_frame,
                text="Комментарий",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color="#374151"
            ).pack(anchor="w", pady=(16, 4))

            comments_entry = ctk.CTkEntry(
                scroll_frame,
                height=38,
                corner_radius=8,
                fg_color="#ffffff",
                border_color="#d1d5db",
                text_color="#374151"
            )
            comments_entry.pack(fill="x", pady=(0, 0))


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

            def save_changes():
                status_label.configure(text="")
                stage_name = stage_menu.get()
                if not stage_name:
                    status_label.configure(text="Выберите этап")
                    return

                stage_id = None
                for s in stages:
                    if s['name'] == stage_name:
                        stage_id = s['id']
                        break

                if stage_id is None:
                    status_label.configure(text="Этап не найден")
                    return

                hire_date = None
                department_id = None

                if stage_id == 4:
                    hire_date = hire_date_entry.get().strip()
                    if not hire_date:
                        status_label.configure(text="Укажите дату найма")
                        return

                    dept_selection = dept_menu.get()
                    department_id = dept_map.get(dept_selection)
                    if not department_id:
                        status_label.configure(text="Выберите отдел")
                        return

                comments = comments_entry.get().strip() or None

                try:
                    print(f"[DEBUG] save_changes: pipeline_id={pipeline_id}, stage_id={stage_id}, manager_id={self.user_id}")
                    success = self.db_client.update_pipeline_stage(
                        pipeline_id=pipeline_id,
                        manager_id=self.user_id,
                        new_stage_id=stage_id,
                        is_supervisor=self.is_supervisor,
                        hire_date=hire_date,
                        department_id=department_id,
                        comments=comments,
                    )

                    if success:
                        messagebox.showinfo("Успех", "Этап изменен")
                        dialog.destroy()
                        self._load_pipeline()

                        if self.on_notification_refresh:
                            self.on_notification_refresh()
                    else:
                        status_label.configure(text="Не удалось изменить этап")
                except Exception as e:
                    status_label.configure(text=f"Ошибка: {e}")

            ctk.CTkButton(
                btn_container,
                text="Сохранить",
                command=save_changes,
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
                text="Просмотреть PDF",
                command=lambda: self._view_pdf_resume(pipeline_id),
                width=140,
                height=BUTTON_HEIGHT,
                corner_radius=BUTTON_RADIUS,
                fg_color="#10b981",
                hover_color="#059669",
                text_color="#ffffff",
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(side="left", padx=(10, 0))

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

        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка при открытии диалога: {e}")

    def _view_pdf_resume(self, pipeline_id: int) -> None:
        """Открыть PDF резюме кандидата."""
        try:
            print(f"[DEBUG PDF] Начало поиска PDF для pipeline_id: {pipeline_id}")


            candidate_query = """
            SELECT cv.* FROM consideration_vacancies cv
            JOIN hiring_pipeline hp ON hp.vacancy_id = cv.id
            WHERE hp.id = %s
            """
            print(f"[DEBUG PDF] Выполнение запроса к БД для получения данных кандидата")
            candidate_data = self.db_client.execute_query(candidate_query, (pipeline_id,))

            if not candidate_data:
                print(f"[DEBUG PDF] ОШИБКА: Данные кандидата не найдены для pipeline_id: {pipeline_id}")
                messagebox.showerror("Ошибка", "Данные кандидата не найдены")
                return

            candidate = candidate_data[0]
            print(f"[DEBUG PDF] Данные кандидата получены:")
            print(f"[DEBUG PDF]   ID: {candidate.get('id')}")
            print(f"[DEBUG PDF]   Имя: {candidate.get('first_name')}")
            print(f"[DEBUG PDF]   Фамилия: {candidate.get('last_name')}")
            print(f"[DEBUG PDF]   Отчество: {candidate.get('middle_name')}")
            print(f"[DEBUG PDF]   Email: {candidate.get('email')}")
            print(f"[DEBUG PDF]   Телефон: {candidate.get('phone')}")


            config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")
            print(f"[DEBUG PDF] Путь к config.json: {config_path}")
            print(f"[DEBUG PDF] Существует ли config.json: {os.path.exists(config_path)}")

            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            output_dir = config.get('output_dir', '~/Desktop/Resume')
            print(f"[DEBUG PDF] Output_dir из config: {output_dir}")
            output_dir = os.path.expanduser(output_dir)
            print(f"[DEBUG PDF] Расширенный путь: {output_dir}")
            print(f"[DEBUG PDF] Существует ли папка: {os.path.exists(output_dir)}")
            print(f"[DEBUG PDF] Это папка: {os.path.isdir(output_dir)}")

            if not os.path.exists(output_dir):
                print(f"[DEBUG PDF] ОШИБКА: Папка не существует: {output_dir}")
                messagebox.showerror("Ошибка", f"Папка не существует: {output_dir}")
                return


            print(f"[DEBUG PDF] Начало поиска PDF файла...")
            pdf_file = self._find_candidate_pdf(candidate, output_dir)

            if pdf_file and os.path.exists(pdf_file):
                print(f"[DEBUG PDF] PDF файл найден: {pdf_file}")
                print(f"[DEBUG PDF] Размер файла: {os.path.getsize(pdf_file)} байт")
                self._open_pdf_file(pdf_file)
            else:
                print(f"[DEBUG PDF] ОШИБКА: PDF файл не найден")
                print(f"[DEBUG PDF] Искомый файл: {pdf_file}")
                messagebox.showerror("Ошибка", f"PDF файл резюме не найден в папке: {output_dir}")

        except Exception as e:
            print(f"[DEBUG PDF] ИСКЛЮЧЕНИЕ: {e}")
            print(f"[DEBUG PDF] Тип ошибки: {type(e).__name__}")
            import traceback
            print(f"[DEBUG PDF] Traceback: {traceback.format_exc()}")
            messagebox.showerror("Ошибка", f"Ошибка при поиске PDF: {e}")

    def _find_candidate_pdf(self, candidate: dict, output_dir: str) -> Optional[str]:
        """Найти PDF файл кандидата в папке разархивации и всех подпапках."""
        try:

            first_name = (candidate.get('first_name') or '').strip()
            last_name = (candidate.get('last_name') or '').strip()
            middle_name = (candidate.get('middle_name') or '').strip()

            print(f"[DEBUG PDF] Поиск PDF для кандидата: {last_name} {first_name} {middle_name or ''}")
            print(f"[DEBUG PDF] Папка поиска: {output_dir}")


            if not first_name or not last_name:
                print(f"[DEBUG PDF] ОШИБКА: Отсутствуют имя или фамилия кандидата")
                print(f"[DEBUG PDF]   Имя: '{first_name}'")
                print(f"[DEBUG PDF]   Фамилия: '{last_name}'")
                return None


            possible_names = []


            base_variants = [
                f"{last_name}_{first_name}",
                f"{first_name}_{last_name}",
                f"{last_name}{first_name}",
                f"{first_name}{last_name}"
            ]


            if middle_name:
                base_variants.extend([
                    f"{last_name}_{first_name}_{middle_name}",
                    f"{last_name}{first_name}{middle_name}"
                ])


            for variant in base_variants:
                possible_names.append(f"{variant}.pdf")
                possible_names.append(f"{variant.upper()}.pdf")
                possible_names.append(f"{variant.lower()}.pdf")
                possible_names.append(f"{variant.capitalize()}.pdf")


            candidate_id = candidate.get('id')
            if candidate_id:
                print(f"[DEBUG PDF] ID кандидата: {candidate_id}")
                for variant in base_variants:
                    possible_names.append(f"{variant}_{candidate_id}.pdf")
                    possible_names.append(f"{candidate_id}_{variant}.pdf")


            for variant in base_variants:
                variant_space = variant.replace('_', ' ')
                possible_names.append(f"{variant_space}.pdf")
                if candidate_id:
                    possible_names.append(f"{variant_space}_{candidate_id}.pdf")


            possible_names = [name for name in possible_names if name and name.strip()]
            print(f"[DEBUG PDF] Всего возможных имен файлов: {len(possible_names)}")
            print(f"[DEBUG PDF] Возможные имена файлов: {possible_names[:10]}...")


            found_files = []
            folder_count = 0
            file_count = 0

            print(f"[DEBUG PDF] Начало рекурсивного поиска в папке: {output_dir}")

            for root, dirs, files in os.walk(output_dir):
                folder_count += 1
                print(f"[DEBUG PDF] Проверка папки #{folder_count}: {root}")
                print(f"[DEBUG PDF]   Подпапок: {len(dirs)}, Файлов: {len(files)}")

                for file in files:
                    file_count += 1
                    if file.lower().endswith('.pdf'):
                        file_path = os.path.join(root, file)
                        found_files.append(file_path)
                        print(f"[DEBUG PDF] Найден PDF #{len(found_files)}: {file}")
                        print(f"[DEBUG PDF]   Полный путь: {file_path}")


                        file_lower = file.lower()
                        for possible_name in possible_names:
                            if possible_name and file_lower == possible_name.lower():
                                print(f"[DEBUG PDF] ✓ ТОЧНОЕ СОВПАДЕНИЕ найдено: {file_path}")
                                return file_path


                        first_lower = first_name.lower()
                        last_lower = last_name.lower()


                        if (first_lower in file_lower and last_lower in file_lower):
                            print(f"[DEBUG PDF] ✓ ЧАСТИЧНОЕ СОВПАДЕНИЕ найдено: {file_path}")
                            print(f"[DEBUG PDF]   Имя '{first_lower}' и фамилия '{last_lower}' найдены в файле")
                            return file_path



                        if middle_name:

                            full_name_variants = [
                                f"{last_name} {first_name} {middle_name}",
                                f"{first_name} {middle_name} {last_name}",
                                f"{last_name}_{first_name}_{middle_name}",
                            ]
                        else:

                            full_name_variants = [
                                f"{last_name} {first_name}",
                                f"{first_name} {last_name}",
                                f"{last_name}_{first_name}",
                            ]


                        file_without_hash = file_lower.split('_')[0] if '_' in file_lower else file_lower
                        for variant in full_name_variants:
                            variant_lower = variant.lower()
                            if variant_lower in file_lower or file_without_hash == variant_lower:
                                print(f"[DEBUG PDF] ✓ СОВПАДЕНИЕ ПО ПОЛНОМУ ИМЕНИ найдено: {file_path}")
                                print(f"[DEBUG PDF]   Вариант '{variant_lower}' найден в файле")
                                return file_path

            print(f"[DEBUG PDF] Поиск завершен:")
            print(f"[DEBUG PDF]   Проверено папок: {folder_count}")
            print(f"[DEBUG PDF]   Проверено файлов: {file_count}")
            print(f"[DEBUG PDF]   Найдено PDF файлов: {len(found_files)}")

            if found_files:
                print(f"[DEBUG PDF] Найденные PDF файлы:")
                for i, pdf_file in enumerate(found_files[:5], 1):
                    print(f"[DEBUG PDF]   {i}. {pdf_file}")
                if len(found_files) > 5:
                    print(f"[DEBUG PDF]   ... и еще {len(found_files) - 5} файлов")
            else:
                print(f"[DEBUG PDF] PDF файлы не найдены в папке: {output_dir}")

            return None

        except Exception as e:
            print(f"[DEBUG PDF] ИСКЛЮЧЕНИЕ при поиске PDF: {e}")
            print(f"[DEBUG PDF] Тип ошибки: {type(e).__name__}")
            import traceback
            print(f"[DEBUG PDF] Traceback: {traceback.format_exc()}")
            return None

    def _open_pdf_file(self, pdf_path: str) -> None:
        """Открыть PDF файл в системной программе по умолчанию."""
        try:
            system = platform.system()

            if system == 'Windows':
                os.startfile(pdf_path)
            elif system == 'Darwin':
                subprocess.run(['open', pdf_path])
            elif system == 'Linux':
                subprocess.run(['xdg-open', pdf_path])
            else:
                messagebox.showerror("Ошибка", "Не поддерживаемая операционная система")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть PDF: {e}")

    def winfo_exists(self) -> bool:
        """Check if the widget still exists in Tkinter."""
        try:
            return self.notebook.winfo_exists()
        except tk.TclError:
            return False
