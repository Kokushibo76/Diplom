from __future__ import annotations

import customtkinter as ctk
from datetime import datetime
from typing import Dict, Any, Optional, Callable


class VacancyDetailWindow(ctk.CTkToplevel):
    

    def __init__(
        self,
        parent,
        request_data: Dict[str, Any],
        on_accept: Optional[Callable[[int], bool]] = None,
        on_close: Optional[Callable[[int, str], bool]] = None,
        refresh_callback: Optional[Callable[[], None]] = None,
        is_archived: bool = False
    ):
        super().__init__(parent)
        self.request_data = request_data
        self.on_accept = on_accept
        self.on_close = on_close
        self.refresh_callback = refresh_callback
        self.is_archived = is_archived

        self._setup_window()
        self._build_ui()
        self._center_window()

    def _setup_window(self) -> None:
        
        self.title("Карточка вакансии")
        self.geometry("600x700")
        self.resizable(False, False)
        self.configure(fg_color="#ffffff")
        self.grab_set()

    def _center_window(self) -> None:
        
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.winfo_screenheight() // 2) - (700 // 2)
        self.geometry(f"600x700+{x}+{y}")

    def _build_ui(self) -> None:
        

        container = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=0)
        container.pack(fill="both", expand=True, padx=24, pady=20)


        self._build_header(container)


        self._build_content(container)


        self._build_buttons(container)

    def _build_header(self, parent) -> None:
        
        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", pady=(0, 16))


        title = self.request_data.get("title", "Без названия")
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#1e1b4b",
            wraplength=550
        ).pack(anchor="w")


        status = self.request_data.get("status", "Неизвестно")
        status_color = self._get_status_color(status)

        status_frame = ctk.CTkFrame(header, fg_color=status_color, corner_radius=6)
        status_frame.pack(anchor="w", pady=(8, 0))

        ctk.CTkLabel(
            status_frame,
            text=status,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#ffffff",
            corner_radius=6
        ).pack(padx=10, pady=4)

    def _build_content(self, parent) -> None:
        

        scroll_frame = ctk.CTkScrollableFrame(
            parent,
            fg_color="#f9fafb",
            corner_radius=12,
            border_width=1,
            border_color="#e5e7eb"
        )
        scroll_frame.pack(fill="both", expand=True, pady=(0, 16))


        self._build_field_section(
            scroll_frame,
            "Навыки",
            self.request_data.get("skills", "Не указаны")
        )

        self._build_field_section(
            scroll_frame,
            "Требуемый стаж",
            self.request_data.get("experience", "Не указан")
        )

        self._build_description_section(
            scroll_frame,
            "Описание вакансии",
            self.request_data.get("description", "Описание отсутствует")
        )


        self._build_metadata_section(scroll_frame)

    def _build_field_section(self, parent, label: str, value: str) -> None:
        
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(
            section,
            text=label,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#6b7280"
        ).pack(anchor="w")

        ctk.CTkLabel(
            section,
            text=value,
            font=ctk.CTkFont(size=13),
            text_color="#1f2937",
            wraplength=500,
            anchor="w",
            justify="left"
        ).pack(anchor="w", pady=(4, 0))

    def _build_description_section(self, parent, label: str, value: str) -> None:
        
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", padx=16, pady=(16, 8))

        ctk.CTkLabel(
            section,
            text=label,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#6b7280"
        ).pack(anchor="w")


        textbox = ctk.CTkTextbox(
            section,
            height=150,
            font=ctk.CTkFont(size=13),
            text_color="#1f2937",
            fg_color="#ffffff",
            border_color="#e5e7eb",
            border_width=1,
            corner_radius=8,
            wrap="word"
        )
        textbox.pack(fill="x", pady=(8, 0))
        textbox.insert("1.0", value)
        textbox.configure(state="disabled")

    def _build_metadata_section(self, parent) -> None:
        
        section = ctk.CTkFrame(parent, fg_color="#f0f2f5", corner_radius=8)
        section.pack(fill="x", padx=16, pady=(16, 16))


        created_at = self.request_data.get("created_at")
        if created_at:
            if isinstance(created_at, datetime):
                date_str = created_at.strftime("%d.%m.%Y %H:%M")
            else:
                date_str = str(created_at)
        else:
            date_str = "Неизвестно"

        self._build_metadata_row(section, "Дата создания:", date_str)


        supervisor = self.request_data.get("supervisor_name", "Не указан")
        self._build_metadata_row(section, "Автор (руководитель):", supervisor)


        manager = self.request_data.get("manager_name")
        if manager:
            self._build_metadata_row(section, "Назначен менеджер:", manager)

    def _build_metadata_row(self, parent, label: str, value: str) -> None:
        
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(8, 0))

        ctk.CTkLabel(
            row,
            text=label,
            font=ctk.CTkFont(size=11),
            text_color="#6b7280",
            width=140,
            anchor="w"
        ).pack(side="left")

        ctk.CTkLabel(
            row,
            text=value,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#4f46e5",
            anchor="w"
        ).pack(side="left", fill="x", expand=True)

    def _build_buttons(self, parent) -> None:
        
        button_frame = ctk.CTkFrame(parent, fg_color="transparent")
        button_frame.pack(fill="x", pady=(0, 8))

        status = self.request_data.get("status", "")
        request_id = self.request_data.get("id")


        if self.is_archived:
            close_btn = ctk.CTkButton(
                button_frame,
                text="Закрыть",
                command=self.destroy,
                width=140,
                height=40,
                font=ctk.CTkFont(size=12, weight="bold"),
                corner_radius=10,
                fg_color="#e5e7eb",
                hover_color="#d1d5db",
                text_color="#374151"
            )
            close_btn.pack(expand=True)
            return


        if status == "Черновик" and request_id and self.on_accept:
            accept_btn = ctk.CTkButton(
                button_frame,
                text="Принять в работу",
                command=self._handle_accept,
                width=160,
                height=40,
                font=ctk.CTkFont(size=12, weight="bold"),
                corner_radius=10,
                fg_color="#4f46e5",
                hover_color="#4338ca",
                text_color="#ffffff"
            )
            accept_btn.pack(side="left", padx=(0, 12))


        if status in ("В работе", "Опубликовано") and request_id and self.on_close:
            close_vacancy_btn = ctk.CTkButton(
                button_frame,
                text="Закрыть вакансию",
                command=self._handle_close,
                width=160,
                height=40,
                font=ctk.CTkFont(size=12, weight="bold"),
                corner_radius=10,
                fg_color="#dc2626",
                hover_color="#b91c1c",
                text_color="#ffffff"
            )
            close_vacancy_btn.pack(side="left", padx=(0, 12))


        close_btn = ctk.CTkButton(
            button_frame,
            text="Закрыть",
            command=self.destroy,
            width=140,
            height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=10,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151"
        )
        close_btn.pack(side="right")

    def _handle_accept(self) -> None:
        
        from tkinter import messagebox

        request_id = self.request_data.get("id")
        title = self.request_data.get("title", "Без названия")

        if messagebox.askyesno("Принять задачу", f"Принять заявку '{title}' в работу?"):
            if self.on_accept and self.on_accept(request_id):
                messagebox.showinfo("Готово", "Задача принята в работу")
                if self.refresh_callback:
                    self.refresh_callback()
                self.destroy()
            else:
                messagebox.showerror("Ошибка", "Не удалось принять задачу")

    def _handle_close(self) -> None:
        
        from tkinter import messagebox

        request_id = self.request_data.get("id")
        title = self.request_data.get("title", "Без названия")


        if not messagebox.askyesno("Закрыть вакансию", f"Закрыть вакансию '{title}'?\n\nЭто действие перенесет заявку в архив."):
            return


        if self.on_close and self.on_close(request_id, ""):
            messagebox.showinfo("Готово", "Вакансия закрыта и перемещена в архив")
            if self.refresh_callback:
                self.refresh_callback()
            self.destroy()
        else:
            messagebox.showerror("Ошибка", "Не удалось закрыть вакансию")

    def _get_status_color(self, status: str) -> str:
        
        colors = {
            "Черновик": "#6b7280",
            "В работе": "#4f46e5",
            "Опубликовано": "#10b981",
            "Закрыто": "#ef4444",
            "Отменено": "#dc2626"
        }
        return colors.get(status, "#6b7280")
