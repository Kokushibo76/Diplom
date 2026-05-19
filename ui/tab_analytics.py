from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
import customtkinter as ctk
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from ui.modern_table import ModernTable



COLORS = {
    "primary": "#4f46e5",
    "primary_dark": "#4338ca",
    "bg_main": "#f0f2f5",
    "bg_card": "#ffffff",
    "text_primary": "#1e1b4b",
    "text_secondary": "#6b7280",
    "border": "#d1d5db",
    "success": "#10b981",
    "warning": "#f59e0b",
    "info": "#8b5cf6",
    "accent": "#ec4899",
    "cyan": "#06b6d4",
}


FONT_TITLE = ("Roboto", 22, "bold")
FONT_HEADING = ("Roboto", 16, "bold")
FONT_LABEL = ("Roboto", 14, "bold")
FONT_BODY = ("Roboto", 14)
FONT_SMALL = ("Roboto", 12)
FONT_BUTTON = ("Roboto", 12, "bold")


class AnalyticsTab:

    def __init__(
        self,
        parent: tk.Widget,
        db_client,
        user_id: int,
        is_supervisor: bool = False,
    ):
        self.db_client = db_client
        self.user_id = user_id
        self.is_supervisor = is_supervisor
        self._progress_bar: Optional[ctk.CTkProgressBar] = None
        self._build(parent)
        self._load_data()

    def _build(self, parent: tk.Widget) -> None:

        self.container = ctk.CTkFrame(parent, fg_color=COLORS["bg_main"], corner_radius=0)
        self.container.pack(fill=tk.BOTH, expand=True)
        self.container.columnconfigure(0, weight=1)
        self.container.rowconfigure(1, weight=1)


        self._build_header()


        self.content_frame = ctk.CTkFrame(self.container, fg_color=COLORS["bg_main"], corner_radius=0)
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))
        self.content_frame.columnconfigure(0, weight=1)
        self.content_frame.rowconfigure(0, weight=1)


        self._build_tab_buttons()


        self.tab_frames: Dict[str, ctk.CTkFrame] = {}
        self._build_funnel_tab()
        self._build_kpi_tab()
        self._build_speed_tab()


        self._switch_tab("funnel")

    def _build_header(self) -> None:
        
        header = ctk.CTkFrame(self.container, fg_color=COLORS["bg_main"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header.columnconfigure(0, weight=1)


        title_row = ctk.CTkFrame(header, fg_color=COLORS["bg_main"], corner_radius=0)
        title_row.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        title_row.columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            title_row,
            text="Аналитическая панель",
            font=FONT_TITLE,
            text_color=COLORS["primary"],
        )
        title.grid(row=0, column=0, sticky="w")


        btn_frame = ctk.CTkFrame(title_row, fg_color=COLORS["bg_main"], corner_radius=0)
        btn_frame.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            btn_frame,
            text="Экспорт всё",
            command=self._export_comprehensive_analytics_csv,
            width=140,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color="white",
        ).pack(side=tk.LEFT, padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text="Экспорт PDF",
            command=self._export_pdf,
            width=140,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
        ).pack(side=tk.LEFT)


        self._progress_bar = ctk.CTkProgressBar(
            header,
            mode="indeterminate",
            height=3,
            corner_radius=0,
            fg_color=COLORS["border"],
            progress_color=COLORS["primary"],
        )
        self._progress_bar.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        self._progress_bar.set(0)


        cards_frame = ctk.CTkFrame(header, fg_color=COLORS["bg_main"], corner_radius=0)
        cards_frame.grid(row=2, column=0, sticky="ew")
        for i in range(3):
            cards_frame.columnconfigure(i, weight=1)

        self.summary_labels = {}
        card_configs = [
            ("Всего в воронке", "total_in_pipeline", COLORS["primary"]),
            ("Нанятых", "hired", COLORS["success"]),
            ("За месяц", "this_month_total", COLORS["warning"]),
            ("Конверсия", "conversion_rate", COLORS["info"]),
            ("Спарсировано", "total_parsed", COLORS["accent"]),
            ("Уникальных", "unique_candidates", COLORS["cyan"]),
        ]

        for i, (title, key, color) in enumerate(card_configs):
            row = i // 3
            col = i % 3
            card = self._create_card(cards_frame, title, key, color)
            card.grid(row=row, column=col, sticky="nsew", padx=10 if col > 0 else 0, pady=10 if row > 0 else 0)

    def _create_card(self, parent: ctk.CTkFrame, title: str, key: str, color: str) -> ctk.CTkFrame:
        
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            font=FONT_SMALL,
            text_color=COLORS["text_secondary"],
        ).grid(row=0, column=0, pady=(12, 4), padx=15)

        value_label = ctk.CTkLabel(
            card,
            text="-",
            font=("Roboto", 24, "bold"),
            text_color=color,
        )
        value_label.grid(row=1, column=0, pady=(0, 12), padx=15)
        self.summary_labels[key] = value_label

        return card

    def _build_tab_buttons(self) -> None:
        
        tabs_frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS["bg_main"], corner_radius=0)
        tabs_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.tab_buttons: Dict[str, ctk.CTkButton] = {}
        tabs = [
            ("funnel", "Воронка найма"),
            ("kpi", "KPI менеджеров"),
            ("speed", "Скорость найма"),
        ]

        for i, (key, label) in enumerate(tabs):
            btn = ctk.CTkButton(
                tabs_frame,
                text=label,
                command=lambda k=key: self._switch_tab(k),
                width=160,
                height=38,
                corner_radius=10,
                font=FONT_BUTTON,
                fg_color=COLORS["primary"] if i == 0 else COLORS["bg_card"],
                hover_color=COLORS["primary_dark"],
                text_color="white" if i == 0 else COLORS["text_primary"],
                border_width=0 if i == 0 else 1,
                border_color=COLORS["border"],
            )
            btn.pack(side=tk.LEFT, padx=(0 if i == 0 else 10, 0))
            self.tab_buttons[key] = btn

    def _switch_tab(self, tab_key: str) -> None:
        
        for key, frame in self.tab_frames.items():
            if key == tab_key:
                frame.grid(row=1, column=0, sticky="nsew")
            else:
                frame.grid_forget()

        for key, btn in self.tab_buttons.items():
            if key == tab_key:
                btn.configure(
                    fg_color=COLORS["primary"],
                    text_color="white",
                    border_width=0,
                )
            else:
                btn.configure(
                    fg_color=COLORS["bg_card"],
                    text_color=COLORS["text_primary"],
                    border_width=1,
                    border_color=COLORS["border"],
                )

    def _build_funnel_tab(self) -> None:
        
        frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS["bg_main"], corner_radius=0)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        self.tab_frames["funnel"] = frame


        controls = ctk.CTkFrame(frame, fg_color=COLORS["bg_main"], corner_radius=0)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkButton(
            controls,
            text="Обновить",
            command=self._load_funnel_data,
            width=120,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color="white",
        ).pack(side=tk.LEFT, padx=(0, 10))

        ctk.CTkButton(
            controls,
            text="Экспорт CSV",
            command=self._export_funnel_csv,
            width=140,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
        ).pack(side=tk.LEFT)


        table_card = ctk.CTkFrame(frame, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)


        columns = [
            {"key": "stage", "header": "Этап", "width": 250, "anchor": "w"},
            {"key": "count", "header": "Количество", "width": 150, "anchor": "center"},
            {"key": "percentage", "header": "% от общего", "width": 150, "anchor": "center"},
        ]
        self.funnel_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#e5e7eb",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=36,
            fg_color=COLORS["bg_card"],
        )
        self.funnel_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

    def _build_kpi_tab(self) -> None:
        
        frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS["bg_main"], corner_radius=0)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        self.tab_frames["kpi"] = frame


        controls = ctk.CTkFrame(frame, fg_color=COLORS["bg_main"], corner_radius=0)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkButton(
            controls,
            text="Обновить",
            command=self._load_kpi_data,
            width=120,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color="white",
        ).pack(side=tk.LEFT, padx=(0, 10))

        ctk.CTkButton(
            controls,
            text="Экспорт CSV",
            command=self._export_kpi_csv,
            width=140,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
        ).pack(side=tk.LEFT)


        table_card = ctk.CTkFrame(frame, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)


        columns = [
            {"key": "manager", "header": "Менеджер", "width": 250, "anchor": "w"},
            {"key": "total", "header": "Всего кандидатов", "width": 150, "anchor": "center"},
            {"key": "hired", "header": "Нанятых", "width": 150, "anchor": "center"},
            {"key": "conversion", "header": "Конверсия (%)", "width": 150, "anchor": "center"},
        ]
        self.kpi_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#e5e7eb",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=36,
            fg_color=COLORS["bg_card"],
        )
        self.kpi_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

    def _build_speed_tab(self) -> None:
        
        frame = ctk.CTkFrame(self.content_frame, fg_color=COLORS["bg_main"], corner_radius=0)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        self.tab_frames["speed"] = frame


        controls = ctk.CTkFrame(frame, fg_color=COLORS["bg_main"], corner_radius=0)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkButton(
            controls,
            text="Обновить",
            command=self._load_speed_data,
            width=120,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_dark"],
            text_color="white",
        ).pack(side=tk.LEFT, padx=(0, 10))

        ctk.CTkButton(
            controls,
            text="Экспорт CSV",
            command=self._export_speed_csv,
            width=140,
            height=36,
            corner_radius=10,
            font=FONT_BUTTON,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
        ).pack(side=tk.LEFT)


        table_card = ctk.CTkFrame(frame, fg_color=COLORS["bg_card"], corner_radius=10, border_width=1, border_color=COLORS["border"])
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.columnconfigure(0, weight=1)
        table_card.rowconfigure(0, weight=1)


        columns = [
            {"key": "current_stage", "header": "Текущий этап", "width": 200, "anchor": "w"},
            {"key": "previous_stage", "header": "Предыдущий этап", "width": 200, "anchor": "w"},
            {"key": "avg_hours", "header": "Среднее (часы)", "width": 130, "anchor": "center"},
            {"key": "avg_days", "header": "Среднее (дни)", "width": 130, "anchor": "center"},
            {"key": "transitions", "header": "Переходов", "width": 130, "anchor": "center"},
        ]
        self.speed_table = ModernTable(
            table_card,
            columns=columns,
            header_color="#e5e7eb",
            odd_row_color="#ffffff",
            even_row_color="#f9fafb",
            header_text_color="#1e1b4b",
            row_text_color="#374151",
            row_height=36,
            fg_color=COLORS["bg_card"],
        )
        self.speed_table.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)

    def _get_date_range(self) -> tuple[Optional[str], Optional[str]]:
        
        return None, None

    def _load_data(self) -> None:
        
        if self._progress_bar:
            self._progress_bar.start()

        self._load_summary()
        self._load_funnel_data()
        self._load_kpi_data()
        self._load_speed_data()

        if self._progress_bar:
            self._progress_bar.stop()
            self._progress_bar.set(1)

    def _load_summary(self) -> None:
        
        try:
            start_date, end_date = self._get_date_range()

            if start_date or end_date:
                funnel_data = self.db_client.get_analytics_by_date_range(start_date, end_date)
                total = sum(row.get("candidates_count", 0) for row in funnel_data)
                hired = next((row.get("candidates_count", 0) for row in funnel_data if row.get("stage_name") == "Нанят"), 0)
                conversion = round((hired / total * 100) if total > 0 else 0, 2)

                self.summary_labels["total_in_pipeline"].configure(text=str(total))
                self.summary_labels["hired"].configure(text=str(hired))
                self.summary_labels["this_month_total"].configure(text=str(total))
                self.summary_labels["conversion_rate"].configure(text=f"{conversion}%")
            else:
                summary = self.db_client.get_dashboard_summary()
                self.summary_labels["total_in_pipeline"].configure(text=str(summary.get("total_in_pipeline", 0)))
                self.summary_labels["hired"].configure(text=str(summary.get("hired", 0)))
                self.summary_labels["this_month_total"].configure(text=str(summary.get("this_month_total", 0)))
                conversion = summary.get("overall_conversion_rate", 0) or 0
                self.summary_labels["conversion_rate"].configure(text=f"{conversion}%")

            parsing_stats = self.db_client.get_parsing_statistics()
            self.summary_labels["total_parsed"].configure(text=str(parsing_stats.get("total_parsed", 0)))
            self.summary_labels["unique_candidates"].configure(text=str(parsing_stats.get("unique_candidates", 0)))
        except Exception as e:
            print(f"Error loading summary: {e}")

    def _load_funnel_data(self) -> None:
        
        try:
            start_date, end_date = self._get_date_range()
            funnel_data = self.db_client.get_analytics_by_date_range(start_date, end_date)
            total = sum(row.get("candidates_count", 0) for row in funnel_data)

            table_data = []
            for row in funnel_data:
                count = row.get("candidates_count", 0)
                percentage = round((count / total * 100) if total > 0 else 0, 2)
                table_data.append({
                    "stage": row.get("stage_name", ""),
                    "count": count,
                    "percentage": f"{percentage}%",
                })

            self.funnel_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading funnel data: {e}")

    def _load_kpi_data(self) -> None:
        
        try:
            start_date, end_date = self._get_date_range()
            manager_id = None if self.is_supervisor else self.user_id
            kpi_data = self.db_client.get_manager_kpis(manager_id, start_date, end_date)

            table_data = []
            for row in kpi_data:
                conversion = row.get("conversion_rate_percent", 0) or 0
                table_data.append({
                    "manager": row.get("manager_name", ""),
                    "total": row.get("total_candidates", 0),
                    "hired": row.get("hired_candidates", 0),
                    "conversion": f"{conversion}%",
                })

            self.kpi_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading KPI data: {e}")

    def _load_speed_data(self) -> None:
        
        try:
            speed_data = self.db_client.get_hiring_speed()

            table_data = []
            for row in speed_data:
                table_data.append({
                    "current_stage": row.get("current_stage_name", ""),
                    "previous_stage": row.get("previous_stage_name", ""),
                    "avg_hours": row.get("avg_hours_in_stage", 0),
                    "avg_days": row.get("avg_days_in_stage", 0),
                    "transitions": row.get("transition_count", 0),
                })

            self.speed_table.set_data(table_data)
        except Exception as e:
            print(f"Error loading speed data: {e}")

    def winfo_exists(self) -> bool:
        
        try:
            return self.container.winfo_exists()
        except tk.TclError:
            return False

    def _register_pdf_fonts(self) -> Tuple[str, str]:
        cached = getattr(self, "_pdf_fonts", None)
        if cached:
            return cached

        fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        regular_path = os.path.join(fonts_dir, "arial.ttf")
        bold_path = os.path.join(fonts_dir, "arialbd.ttf")
        try:
            if os.path.isfile(regular_path):
                pdfmetrics.registerFont(TTFont("HR-Arial", regular_path))
            if os.path.isfile(bold_path):
                pdfmetrics.registerFont(TTFont("HR-Arial-Bold", bold_path))
            if os.path.isfile(regular_path):
                self._pdf_fonts = ("HR-Arial", "HR-Arial-Bold")
                return self._pdf_fonts
        except Exception:
            pass

        self._pdf_fonts = ("Helvetica", "Helvetica-Bold")
        return self._pdf_fonts

    def _pdf_text_styles(self, font_name: str, font_bold: str) -> Dict[str, Any]:
        styles = getSampleStyleSheet()

        title_style = styles["Title"]
        title_style.fontName = font_bold
        title_style.fontSize = 18
        title_style.textColor = colors.HexColor("#1f2937")

        heading_style = styles["Heading2"]
        heading_style.fontName = font_bold
        heading_style.fontSize = 14
        heading_style.textColor = colors.HexColor("#4f46e5")

        normal_style = styles["Normal"]
        normal_style.fontName = font_name
        normal_style.fontSize = 11
        normal_style.textColor = colors.HexColor("#374151")

        return {
            "title": title_style,
            "heading": heading_style,
            "normal": normal_style,
        }

    def _pdf_table_style(self, font_name: str, font_bold: str, header_color: str) -> TableStyle:
        return TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_color)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME", (0, 0), (-1, 0), font_bold),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("FONTNAME", (0, 1), (-1, -1), font_name),
            ("FONTSIZE", (0, 1), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ("TOPPADDING", (0, 0), (-1, 0), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ])

    def _append_pdf_section(
        self,
        story: List[Any],
        title: str,
        headers: List[str],
        rows: List[List[str]],
        col_widths: List[float],
        font_name: str,
        font_bold: str,
        text_styles: Dict[str, Any],
        header_color: str = "#4f46e5",
    ) -> None:
        story.append(Paragraph(title, text_styles["heading"]))
        story.append(Spacer(1, 0.1 * inch))

        if not rows:
            story.append(Paragraph("Данные отсутствуют", text_styles["normal"]))
            story.append(Spacer(1, 0.3 * inch))
            return

        table_data = [headers] + rows
        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        table.setStyle(self._pdf_table_style(font_name, font_bold, header_color))
        story.append(table)
        story.append(Spacer(1, 0.35 * inch))

    @staticmethod
    def _format_dt(value: Any) -> str:
        if not value:
            return "—"
        text = str(value)
        if len(text) >= 10 and text[4] == "-":
            try:
                return datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S").strftime("%d.%m.%Y %H:%M")
            except ValueError:
                try:
                    return datetime.strptime(text[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
                except ValueError:
                    pass
        return text

    def _manager_funnel_summary(self, funnel_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        by_stage: Dict[str, int] = defaultdict(int)
        this_month = 0
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        for row in funnel_records:
            stage = row.get("stage_name") or "Неизвестно"
            by_stage[stage] += 1
            updated = row.get("updated_at")
            if updated:
                if isinstance(updated, datetime):
                    dt = updated
                else:
                    try:
                        dt = datetime.strptime(str(updated)[:19], "%Y-%m-%d %H:%M:%S")
                    except ValueError:
                        dt = None
                if dt and dt >= month_start:
                    this_month += 1

        total = len(funnel_records)
        hired = by_stage.get("Нанят", 0)
        conversion = round((hired / total) * 100, 2) if total else 0

        return {
            "total_in_pipeline": total,
            "hired": hired,
            "rejected": by_stage.get("Отклонен", 0),
            "new_candidates": by_stage.get("Новый", 0),
            "under_review": by_stage.get("На рассмотрении", 0),
            "interview": by_stage.get("Собеседование", 0),
            "this_month_total": this_month,
            "conversion": conversion,
            "by_stage": dict(by_stage),
        }

    def _export_pdf(self) -> None:
        """Export analytics data to PDF."""
        try:
            manager_id = None if self.is_supervisor else self.user_id
            start_date, end_date = self._get_date_range()
            suffix = "manager" if manager_id else "hr"
            file_path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
                initialfile=f"analytics_{suffix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            )
            if not file_path:
                return

            font_name, font_bold = self._register_pdf_fonts()
            text_styles = self._pdf_text_styles(font_name, font_bold)

            doc = SimpleDocTemplate(
                file_path,
                pagesize=A4,
                rightMargin=50,
                leftMargin=50,
                topMargin=50,
                bottomMargin=36,
            )
            story: List[Any] = []

            report_title = (
                "ОТЧЁТ ПО АНАЛИТИКЕ HR"
                if self.is_supervisor
                else "ОТЧЁТ ПО АНАЛИТИКЕ МЕНЕДЖЕРА"
            )
            story.append(Paragraph(report_title, text_styles["title"]))
            story.append(Spacer(1, 0.15 * inch))
            story.append(
                Paragraph(
                    f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                    text_styles["normal"],
                )
            )

            kpi_data = self.db_client.get_manager_kpis(manager_id, start_date, end_date)
            if manager_id and kpi_data:
                story.append(
                    Paragraph(
                        f"Менеджер: {kpi_data[0].get('manager_name', '—')}",
                        text_styles["normal"],
                    )
                )
                if kpi_data[0].get("manager_email"):
                    story.append(
                        Paragraph(
                            f"Email: {kpi_data[0]['manager_email']}",
                            text_styles["normal"],
                        )
                    )
            story.append(Spacer(1, 0.25 * inch))

            parsing_stats = self.db_client.get_parsing_statistics()
            funnel_records = self.db_client.get_hiring_funnel(
                manager_id if manager_id else 0,
                self.is_supervisor,
            )

            if manager_id:
                summary = self._manager_funnel_summary(funnel_records)
                summary_rows = [
                    ["Всего кандидатов в воронке", str(summary["total_in_pipeline"])],
                    ["Новые", str(summary["new_candidates"])],
                    ["На рассмотрении", str(summary["under_review"])],
                    ["Собеседование", str(summary["interview"])],
                    ["Наняты", str(summary["hired"])],
                    ["Отклонены", str(summary["rejected"])],
                    ["Обновлено за текущий месяц", str(summary["this_month_total"])],
                    ["Конверсия в найм", f"{summary['conversion']}%"],
                    ["Всего спарсировано (система)", str(parsing_stats.get("total_parsed", 0))],
                    ["Уникальных кандидатов", str(parsing_stats.get("unique_candidates", 0))],
                    ["Дубликатов при парсинге", str(parsing_stats.get("duplicates", 0))],
                    ["Переведено в воронку (всего)", str(parsing_stats.get("in_pipeline", 0))],
                ]
            else:
                dashboard = self.db_client.get_dashboard_summary()
                summary_rows = [
                    ["Всего кандидатов в воронке", str(dashboard.get("total_in_pipeline", 0))],
                    ["Новые", str(dashboard.get("new_candidates", 0))],
                    ["На рассмотрении", str(dashboard.get("under_review", 0))],
                    ["Собеседование", str(dashboard.get("interview", 0))],
                    ["Наняты", str(dashboard.get("hired", 0))],
                    ["Отклонены", str(dashboard.get("rejected", 0))],
                    ["За текущий месяц", str(dashboard.get("this_month_total", 0))],
                    ["Нанято за месяц", str(dashboard.get("this_month_hired", 0))],
                    [
                        "Общая конверсия",
                        f"{dashboard.get('overall_conversion_rate', 0) or 0}%",
                    ],
                    ["Всего спарсировано", str(parsing_stats.get("total_parsed", 0))],
                    ["Уникальных кандидатов", str(parsing_stats.get("unique_candidates", 0))],
                    ["Дубликатов при парсинге", str(parsing_stats.get("duplicates", 0))],
                ]

            self._append_pdf_section(
                story,
                "1. СВОДНЫЕ ПОКАЗАТЕЛИ",
                ["Показатель", "Значение"],
                summary_rows,
                [4.2 * inch, 2.0 * inch],
                font_name,
                font_bold,
                text_styles,
            )

            if manager_id:
                stage_order_map = {
                    row.get("stage_name"): row.get("stage_order", 99)
                    for row in funnel_records
                }
                funnel_stats_source = [
                    [stage, str(summary["by_stage"][stage])]
                    for stage in sorted(
                        summary["by_stage"].keys(),
                        key=lambda name: stage_order_map.get(name, 99),
                    )
                ]
            else:
                funnel_stats_source = [
                    [row.get("stage_name", ""), str(row.get("candidates_count", 0))]
                    for row in self.db_client.get_hiring_funnel_stats()
                ]

            self._append_pdf_section(
                story,
                "2. ВОРОНКА НАЙМА ПО ЭТАПАМ",
                ["Этап", "Количество кандидатов"],
                funnel_stats_source,
                [4.2 * inch, 2.0 * inch],
                font_name,
                font_bold,
                text_styles,
                header_color="#10b981",
            )

            if kpi_data:
                kpi_rows = [
                    [
                        row.get("manager_name", ""),
                        str(row.get("total_candidates", 0)),
                        str(row.get("hired_candidates", 0)),
                        f"{row.get('conversion_rate_percent', 0) or 0}%",
                    ]
                    for row in kpi_data
                ]
                self._append_pdf_section(
                    story,
                    "3. KPI МЕНЕДЖЕРОВ",
                    ["ФИО менеджера", "Всего", "Нанято", "Конверсия"],
                    kpi_rows,
                    [2.6 * inch, 1.1 * inch, 1.1 * inch, 1.4 * inch],
                    font_name,
                    font_bold,
                    text_styles,
                    header_color="#f59e0b",
                )

            speed_data = self.db_client.get_hiring_speed()
            speed_rows = [
                [
                    row.get("current_stage_name", "") or "—",
                    row.get("previous_stage_name", "") or "—",
                    str(row.get("avg_hours_in_stage", 0) or 0),
                    str(row.get("avg_days_in_stage", 0) or 0),
                    str(row.get("transition_count", 0) or 0),
                ]
                for row in speed_data
            ]
            self._append_pdf_section(
                story,
                "4. СКОРОСТЬ ПРОХОЖДЕНИЯ ЭТАПОВ",
                [
                    "Текущий этап",
                    "Предыдущий этап",
                    "Среднее (ч)",
                    "Среднее (дн)",
                    "Переходов",
                ],
                speed_rows,
                [1.5 * inch, 1.5 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch],
                font_name,
                font_bold,
                text_styles,
                header_color="#8b5cf6",
            )

            candidate_rows = []
            for row in funnel_records[:40]:
                candidate_rows.append([
                    (row.get("candidate_full_name") or "").strip() or "—",
                    row.get("vacancy_title", "") or "—",
                    row.get("stage_name", "") or "—",
                    row.get("candidate_city", "") or "—",
                    self._format_dt(row.get("updated_at")),
                ])
            section_num = 5 if kpi_data else 4
            self._append_pdf_section(
                story,
                f"{section_num}. КАНДИДАТЫ В ВОРОНКЕ"
                + (" (первые 40)" if len(funnel_records) > 40 else ""),
                ["ФИО", "Вакансия", "Этап", "Город", "Обновлено"],
                candidate_rows,
                [1.5 * inch, 1.6 * inch, 1.2 * inch, 0.9 * inch, 1.0 * inch],
                font_name,
                font_bold,
                text_styles,
                header_color="#06b6d4",
            )

            story.append(Spacer(1, 0.2 * inch))
            story.append(
                Paragraph(
                    "Отчёт сформирован автоматически системой HR Department",
                    text_styles["normal"],
                )
            )

            doc.build(story)
            messagebox.showinfo("Успех", f"PDF отчёт сохранён:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось создать PDF:\n{e}")

    def _export_funnel_csv(self) -> None:
        """Export hiring funnel data to CSV."""
        try:
            manager_id = None if self.is_supervisor else self.user_id
            funnel_data = self.db_client.get_hiring_funnel(manager_id, self.is_supervisor)
            if not funnel_data:
                messagebox.showwarning("Предупреждение", "Нет данных для экспорта")
                return

            df = pd.DataFrame(funnel_data)
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=f"Report_Funnel_{datetime.now().strftime('%Y-%m-%d')}.csv"
            )
            if not file_path:
                return

            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            messagebox.showinfo("Успех", f"CSV сохранён:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать:\n{e}")

    def _export_kpi_csv(self) -> None:
        """Export manager KPIs data to CSV."""
        try:
            start_date, end_date = self._get_date_range()
            manager_id = None if self.is_supervisor else self.user_id
            kpi_data = self.db_client.get_manager_kpis(manager_id, start_date, end_date)
            if not kpi_data:
                messagebox.showwarning("Предупреждение", "Нет данных для экспорта")
                return

            df = pd.DataFrame(kpi_data)
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=f"Report_KPI_{datetime.now().strftime('%Y-%m-%d')}.csv"
            )
            if not file_path:
                return

            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            messagebox.showinfo("Успех", f"CSV сохранён:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать:\n{e}")

    def _export_speed_csv(self) -> None:
        """Export hiring speed data to CSV."""
        try:
            speed_data = self.db_client.get_hiring_speed()
            if not speed_data:
                messagebox.showwarning("Предупреждение", "Нет данных для экспорта")
                return

            df = pd.DataFrame(speed_data)
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv")],
                initialfile=f"Report_Speed_{datetime.now().strftime('%Y-%m-%d')}.csv"
            )
            if not file_path:
                return

            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            messagebox.showinfo("Успех", f"CSV сохранён:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать:\n{e}")

    def _export_comprehensive_analytics_csv(self) -> None:
        """Export comprehensive analytics data from all database tables to CSV."""
        try:
            start_date, end_date = self._get_date_range()
            manager_id = None if self.is_supervisor else self.user_id

            directory = filedialog.askdirectory(title="Выберите папку для сохранения аналитики")
            if not directory:
                return

            export_results = []


            funnel_data = self.db_client.get_hiring_funnel(manager_id, self.is_supervisor)
            if funnel_data:
                df_funnel = pd.DataFrame(funnel_data)
                funnel_path = f"{directory}/01_Воронка_найма_{datetime.now().strftime('%Y-%m-%d')}.csv"
                df_funnel.to_csv(funnel_path, index=False, encoding='utf-8-sig')
                export_results.append(f"Воронка найма: {len(df_funnel)} записей")


            kpi_data = self.db_client.get_manager_kpis(manager_id, start_date, end_date)
            if kpi_data:
                df_kpi = pd.DataFrame(kpi_data)
                kpi_path = f"{directory}/02_KPI_менеджеров_{datetime.now().strftime('%Y-%m-%d')}.csv"
                df_kpi.to_csv(kpi_path, index=False, encoding='utf-8-sig')
                export_results.append(f"KPI менеджеров: {len(df_kpi)} записей")


            speed_data = self.db_client.get_hiring_speed()
            if speed_data:
                df_speed = pd.DataFrame(speed_data)
                speed_path = f"{directory}/03_Скорость_найма_{datetime.now().strftime('%Y-%m-%d')}.csv"
                df_speed.to_csv(speed_path, index=False, encoding='utf-8-sig')
                export_results.append(f"Скорость найма: {len(df_speed)} записей")


            summary = self.db_client.get_dashboard_summary()
            if summary:
                df_summary = pd.DataFrame([summary])
                summary_path = f"{directory}/04_Сводные_показатели_{datetime.now().strftime('%Y-%m-%d')}.csv"
                df_summary.to_csv(summary_path, index=False, encoding='utf-8-sig')
                export_results.append("Сводные показатели: 1 запись")


            parsing_stats = self.db_client.get_parsing_statistics()
            if parsing_stats:
                df_parsing = pd.DataFrame([parsing_stats])
                parsing_path = f"{directory}/05_Статистика_парсинга_{datetime.now().strftime('%Y-%m-%d')}.csv"
                df_parsing.to_csv(parsing_path, index=False, encoding='utf-8-sig')
                export_results.append("Статистика парсинга: 1 запись")

            if export_results:
                messagebox.showinfo(
                    "Успех",
                    f"Аналитика экспортирована:\n{directory}\n\n" + "\n".join(export_results)
                )
            else:
                messagebox.showwarning("Предупреждение", "Нет данных для экспорта")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать:\n{e}")

