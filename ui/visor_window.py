from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional, Dict, Any, List
import customtkinter as ctk

from app.auth_service import User
from app.config import Config
from app.db_client import DBClient
from ui.tab_hiring_pipeline import HiringPipelineTab
from ui.tab_profile_modern import ProfileTabModern
from ui.modern_table import ModernTable
from ui.ui_style_guide import (
    ACCENT_PRIMARY,
    ACCENT_PRIMARY_DARK,
    BORDER_COLOR,
    BUTTON_HEIGHT,
    BUTTON_RADIUS,
    CONTROL_GAP,
    DANGER_COLOR,
    PAGE_PAD_X,
    TABLE_PAD_BOTTOM,
)


class VisorWindow:

    def __init__(self, root: tk.Tk, user: User, config, logout_handler=None, parent_window=None):
        self.root = root
        self.user = user
        self.config = config
        self.db_client = DBClient(config.db)
        self.logout_handler = logout_handler
        self.parent_window = parent_window
        self.current_tab = "vacancy_requests"
        self.nav_buttons = {}
        self.notification_badge = None
        self.unread_count = 0
        self._after_ids: List[int] = []
        self._is_logout_dialog_open = False

        self.db_client.connect()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._center_window()
        self.root.protocol("WM_DELETE_WINDOW", self._handle_logout)


        after_id = self.root.after(500, self._update_notification_count)
        self._after_ids.append(after_id)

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
            text="Панель руководителя",
            font=ctk.CTkFont(size=11),
            text_color="#a5b4fc",
        ).pack(anchor="w", pady=(4, 0))

        sep = ctk.CTkCanvas(inner, width=184, height=1, bg="#312e81", highlightthickness=0, bd=0)
        sep.pack(anchor="w", padx=20, pady=(20, 8))
        sep.create_rectangle(0, 0, 184, 1, fill="#6366f1", outline="")

        nav_frame = ctk.CTkFrame(inner, fg_color="transparent")
        nav_frame.pack(fill="x", padx=8)

        for key, label in [("vacancy_requests", "Заявки на вакансии"), ("hiring_pipeline", "Воронка найма"), ("profile", "Профиль")]:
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
        self.page_title = ctk.CTkLabel(title_block, text="Панель руководителя", font=ctk.CTkFont(size=21, weight="bold"), text_color="#1e1b4b")
        self.page_title.pack(anchor="w")
        ctk.CTkLabel(title_block, text="Контроль воронки и показателей", font=ctk.CTkFont(size=12), text_color="#6b7280").pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="#ffffff", corner_radius=14, border_width=1, border_color=BORDER_COLOR)
        right.pack(side="right", padx=0, pady=6)


        notification_frame = ctk.CTkFrame(right, fg_color="transparent", width=44, height=36)
        notification_frame.pack(side="left", padx=(12, 8), pady=8)
        notification_frame.pack_propagate(False)

        self.notification_icon = ctk.CTkButton(
            notification_frame, text="\U0001F514", command=self._show_notifications,
            width=44, height=36, font=ctk.CTkFont(size=16),
            corner_radius=8, fg_color="#f0f2f5", hover_color="#e5e7eb",
            text_color="#4f46e5"
        )
        self.notification_icon.pack(fill="both", expand=True)


        self.notification_badge = ctk.CTkLabel(
            notification_frame, text="0", font=ctk.CTkFont(size=10, weight="bold"),
            fg_color="#ef4444", text_color="#ffffff", corner_radius=9,
            width=18, height=18
        )
        self.notification_badge.place_forget()

        ctk.CTkLabel(right, text=self.user.full_name, font=ctk.CTkFont(size=12, weight="bold"), text_color="#4b5563").pack(side="left", padx=(0, 10), pady=8)
        ctk.CTkButton(
            right, text="Выход", command=self._handle_logout, width=90, height=34,
            font=ctk.CTkFont(size=12, weight="bold"), corner_radius=10,
            fg_color=DANGER_COLOR, hover_color="#dc2626", text_color="#ffffff"
        ).pack(side="left", padx=(0, 12), pady=8)

    def _build_content_area(self, parent) -> None:
        self.content_frame = ctk.CTkScrollableFrame(parent, fg_color="#ffffff", corner_radius=16, border_width=1, border_color=BORDER_COLOR, label_text="")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.tab_frames = {}
        self.tab_frames["vacancy_requests"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["hiring_pipeline"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["profile"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")

        self._build_vacancy_requests_tab(self.tab_frames["vacancy_requests"])
        self._build_hiring_pipeline_tab(self.tab_frames["hiring_pipeline"])
        self._build_profile_tab(self.tab_frames["profile"])

        self._switch_tab("vacancy_requests")


    def _build_hiring_pipeline_tab(self, parent):
        pipeline_host = ctk.CTkFrame(parent, fg_color="#ffffff")
        pipeline_host.pack(fill="both", expand=True)
        self.hiring_pipeline_tab = HiringPipelineTab(
            pipeline_host,
            self.db_client,
            self.user.id,
            is_supervisor=True
        )

    def _build_profile_tab(self, parent):
        self.profile_tab = ProfileTabModern(
            parent,
            self.user,
            self._handle_logout,
            db_client=self.db_client
        )

    def _build_vacancy_requests_tab(self, parent):
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=PAGE_PAD_X, pady=(16, 12))

        ctk.CTkLabel(header, text="Заявки на вакансии", font=ctk.CTkFont(size=15, weight="bold"), text_color="#1e1b4b").pack(side="left")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")
        ctk.CTkButton(
            actions,
            text="Обновить",
            command=self._load_vacancy_requests_data,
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
            text="+ Новая заявка",
            command=self._open_vacancy_request_form,
            width=140,
            height=BUTTON_HEIGHT,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=BUTTON_RADIUS,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_PRIMARY_DARK,
            text_color="#ffffff",
        ).pack(side="left")

        self._create_vacancy_requests_table(parent)

    def _create_vacancy_requests_table(self, parent):

        table_container = ctk.CTkFrame(parent, fg_color="#ffffff", corner_radius=12)
        table_container.pack(fill="both", expand=True, padx=16, pady=(0, TABLE_PAD_BOTTOM))
        table_container.columnconfigure(0, weight=1)
        table_container.rowconfigure(1, weight=1)


        title_frame = ctk.CTkFrame(table_container, fg_color="transparent", corner_radius=0)
        title_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 8))
        ctk.CTkLabel(
            title_frame,
            text="Заявки на вакансии",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#1e1b4b",
            fg_color="transparent",
        ).pack(side="left")


        columns = [
            {"key": "id", "header": "ID", "width": 60, "anchor": "center"},
            {"key": "title", "header": "Название", "width": 280, "anchor": "w"},
            {"key": "status", "header": "Статус", "width": 140, "anchor": "center"},
            {"key": "manager_name", "header": "Назначен менеджеру", "width": 200, "anchor": "w"},
            {"key": "created_at", "header": "Дата создания", "width": 160, "anchor": "center"},
        ]

        self.vacancy_requests_table = ModernTable(
            table_container,
            columns=columns,
            row_height=40,
        )
        self.vacancy_requests_table.grid(row=1, column=0, sticky="nsew", padx=16, pady=(8, 16))

        self._load_vacancy_requests_data()

    def _load_vacancy_requests_data(self):
        try:
            self.vacancy_requests_data = self.db_client.get_all_vacancy_requests()

            table_data = []
            for request in self.vacancy_requests_data:
                created_at = request.get("created_at")
                table_data.append({
                    "id": request.get("id", ""),
                    "title": request.get("title", ""),
                    "status": request.get("status", ""),
                    "manager_name": request.get("manager_name", "Не назначен"),
                    "created_at": created_at.strftime("%Y-%m-%d %H:%M") if created_at else "",
                })

            self.vacancy_requests_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading vacancy requests: {e}")
            self.vacancy_requests_table.set_data([{
                "id": "Ошибка",
                "title": "Не удалось загрузить данные",
                "status": "",
                "manager_name": "",
                "created_at": "",
            }])

    def _open_vacancy_request_form(self):
        form_win = ctk.CTkToplevel(self.root)
        form_win.title("Новая заявка на вакансию")
        form_win.geometry("680x650")
        form_win.resizable(False, False)
        form_win.configure(fg_color="#ffffff")
        form_win.transient(self.root)
        form_win.grab_set()


        container = ctk.CTkFrame(form_win, fg_color="#ffffff", corner_radius=0)
        container.pack(fill="both", expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_rowconfigure(0, weight=1)
        container.grid_rowconfigure(1, weight=0)


        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Новая заявка на вакансию",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1e1b4b",
        ).grid(row=0, column=0, sticky="w", pady=(0, 16))


        scroll_frame = ctk.CTkScrollableFrame(
            container,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.grid(row=0, column=0, sticky="nsew", padx=24, pady=(60, 80))

        fields = {}
        field_defs = [
            ("Название вакансии", "title"),
            ("Требуемые навыки", "skills"),
            ("Требуемый стаж", "experience"),
        ]

        for idx, (label_text, key) in enumerate(field_defs):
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
            fields[key] = entry


        ctk.CTkLabel(
            scroll_frame,
            text="Описание",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#374151"
        ).pack(anchor="w", pady=(16, 4))
        description_text = ctk.CTkTextbox(
            scroll_frame,
            height=150,
            corner_radius=8,
            fg_color="#ffffff",
            border_color="#d1d5db"
        )
        description_text.pack(fill="x", pady=(0, 0))
        fields["description"] = description_text


        managers = self.db_client.get_managers()
        manager_names = [m.get("full_name", "") for m in managers]
        manager_by_name = {m.get("full_name", ""): m.get("id") for m in managers}

        ctk.CTkLabel(
            scroll_frame,
            text="Назначить менеджеру *",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#374151"
        ).pack(anchor="w", pady=(16, 4))
        manager_menu = ctk.CTkOptionMenu(
            scroll_frame,
            values=manager_names if manager_names else ["Нет доступных менеджеров"],
            height=38,
            corner_radius=8,
            fg_color="#ffffff",
            button_color="#e5e7eb",
            button_hover_color="#d1d5db",
            text_color="#374151",
            text_color_disabled="#9ca3af",
        )
        manager_menu.pack(fill="x", pady=(0, 0))
        if manager_names:
            manager_menu.set(manager_names[0])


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

        def save_vacancy_request():
            status_label.configure(text="")
            title = fields["title"].get().strip()
            skills = fields["skills"].get().strip()
            experience = fields["experience"].get().strip()
            description = fields["description"].get("1.0", "end").strip()
            selected_manager = manager_menu.get()

            if not title:
                status_label.configure(text="Заполните название вакансии")
                return

            if not selected_manager or selected_manager == "Нет доступных менеджеров":
                status_label.configure(text="Выберите менеджера")
                return

            assigned_manager_id = manager_by_name.get(selected_manager)
            if not assigned_manager_id:
                status_label.configure(text="Ошибка выбора менеджера")
                return

            request_id = self.db_client.create_vacancy_request(
                title=title,
                skills=skills,
                experience=experience,
                description=description,
                supervisor_id=self.user.id,
                assigned_manager_id=assigned_manager_id
            )

            if request_id:

                message = f"Новая заявка на вакансию: {title}"
                self.db_client.create_notification(assigned_manager_id, message)

                messagebox.showinfo("Готово", "Заявка на вакансию создана и отправлена менеджеру")
                form_win.destroy()
                self._load_vacancy_requests_data()
            else:
                status_label.configure(text="Не удалось создать заявку")

        ctk.CTkButton(
            btn_container,
            text="Отправить менеджеру",
            command=save_vacancy_request,
            width=160,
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

    def _switch_tab(self, tab_key: str) -> None:
        self.current_tab = tab_key

        titles = {
            "vacancy_requests": "Заявки на вакансии",
            "hiring_pipeline": "Воронка найма",
            "profile": "Профиль"
        }
        self.page_title.configure(text=titles.get(tab_key, ""))

        for key, frame in self.tab_frames.items():
            frame.pack_forget()

        self.tab_frames[tab_key].pack(fill="both", expand=True)

        for key, btn in self.nav_buttons.items():
            if key == tab_key:
                btn.configure(fg_color="#4f46e5", text_color="#ffffff")
            else:
                btn.configure(fg_color="transparent", text_color="#c7d2fe")

    def _handle_logout(self, event=None):
        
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


        if self.logout_handler:
            try:
                self.logout_handler()
            except Exception as e:
                print(f"Error in logout handler: {e}")
        try:
            self.root.destroy()
        except Exception:
            pass

    def _update_notification_count(self) -> None:
        
        try:

            if not self.root.winfo_exists():
                return
            self.unread_count = self.db_client.get_unread_count(self.user.id)
            if self.unread_count > 0:
                badge_text = "99+" if self.unread_count > 99 else str(self.unread_count)
                if self.notification_badge.winfo_exists():
                    self.notification_badge.configure(text=badge_text)
                    self.notification_badge.place(relx=1.0, rely=0.0, x=3, y=-4, anchor="ne")
                    self.notification_badge.lift()
            else:
                if self.notification_badge.winfo_exists():
                    self.notification_badge.place_forget()
        except Exception as e:
            print(f"Error updating notification count: {e}")

    def _show_notifications(self) -> None:
        
        try:
            notifications = self.db_client.get_notifications(self.user.id)

            dialog = ctk.CTkToplevel(self.root)
            dialog.title("Уведомления")
            dialog.geometry("500x400")
            dialog.resizable(True, True)
            dialog.configure(fg_color="#ffffff")
            dialog.transient(self.root)
            dialog.grab_set()

            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
            y = (dialog.winfo_screenheight() // 2) - (400 // 2)
            dialog.geometry(f"500x400+{x}+{y}")

            content_frame = ctk.CTkFrame(dialog, fg_color="#f9fafb")
            content_frame.pack(fill="both", expand=True)

            scroll_frame = ctk.CTkScrollableFrame(
                content_frame, fg_color="transparent", corner_radius=0
            )
            scroll_frame.pack(fill="both", expand=True, padx=16, pady=16)

            if not notifications:
                ctk.CTkLabel(
                    scroll_frame, text="Нет уведомлений",
                    font=ctk.CTkFont(size=14), text_color="#6b7280"
                ).pack(pady=40)
            else:
                for notif in notifications:
                    notif_frame = ctk.CTkFrame(
                        scroll_frame, fg_color="#ffffff", corner_radius=8,
                        border_width=1, border_color="#e5e7eb"
                    )
                    notif_frame.pack(fill="x", pady=8)

                    bg_color = "#f0f9ff" if not notif['is_read'] else "#ffffff"
                    notif_frame.configure(fg_color=bg_color)

                    content_row = ctk.CTkFrame(notif_frame, fg_color="transparent")
                    content_row.pack(fill="x", padx=12, pady=(10, 5))

                    message_label = ctk.CTkLabel(
                        content_row, text=notif['message'],
                        font=ctk.CTkFont(size=12), text_color="#1f2937",
                        wraplength=380, anchor="w"
                    )
                    message_label.pack(side="left", fill="x", expand=True)

                    delete_btn = ctk.CTkButton(
                        content_row, text="\u2715", width=28, height=28,
                        font=ctk.CTkFont(size=12), fg_color="transparent",
                        hover_color="#fca5a5", text_color="#ef4444", corner_radius=6
                    )
                    delete_btn.pack(side="right", padx=(8, 0))

                    created_at = notif.get("created_at")
                    time_str = created_at.strftime("%d.%m.%Y %H:%M") if created_at else ""
                    time_label = ctk.CTkLabel(
                        notif_frame, text=time_str,
                        font=ctk.CTkFont(size=10), text_color="#9ca3af"
                    )
                    time_label.pack(anchor="w", padx=12, pady=(0, 8))

                    def on_click(event, n_id=notif['id'], is_read=notif['is_read'], frame=notif_frame):
                        if not is_read:
                            self.db_client.mark_notification_read(n_id)
                            self._update_notification_count()
                            frame.configure(fg_color="#ffffff")

                    def on_delete(n_id=notif['id'], frame=notif_frame):
                        if self.db_client.delete_notification(n_id):
                            self._update_notification_count()
                            frame.destroy()
                            remaining = [c for c in scroll_frame.winfo_children() if c.winfo_exists()]
                            if not remaining:
                                ctk.CTkLabel(
                                    scroll_frame, text="Нет уведомлений",
                                    font=ctk.CTkFont(size=14), text_color="#6b7280"
                                ).pack(pady=40)

                    delete_btn.configure(command=on_delete)

                    notif_frame.bind("<Button-1>", on_click)
                    message_label.bind("<Button-1>", on_click)
                    time_label.bind("<Button-1>", on_click)

            self._update_notification_count()

        except Exception as e:
            print(f"Error showing notifications: {e}")

    def _center_window(self) -> None:
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (1200 // 2)
        y = (self.root.winfo_screenheight() // 2) - (700 // 2)
        self.root.geometry(f"1200x700+{x}+{y}")

    def show(self) -> None:
        self.root.deiconify()

    def hide(self) -> None:
        self.root.withdraw()
