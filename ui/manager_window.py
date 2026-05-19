from __future__ import annotations

import tkinter as tk
import threading
from typing import Optional
from pathlib import Path
import customtkinter as ctk

from app.auth_service import User
from app.config import Config
from app.db_client import DBClient
from ui.tab_parser import ParserTab
from ui.tab_settings import SettingsTab
from ui.tab_token_modern import TokenTabModern as TokenTab
from ui.tab_profile_modern import ProfileTabModern as ProfileTab
from ui.tab_hiring_pipeline import HiringPipelineTab
from ui.tab_analytics import AnalyticsTab


from ui.manager_notifications import NotificationManager
from ui.manager_vacancy_tasks import VacancyTaskManager
from ui.manager_archive import ArchiveManager
from ui.manager_parser import ParserManager
from ui.manager_helpers import ConfigManager, UIHelper, LogoutHelper, SettingsHelper, TokenHelper


class ManagerWindow:

    def __init__(
        self,
        root: tk.Tk,
        user: User,
        config=None,
        logout_handler=None,
        parent_window=None,
        config_path: Path = None,
    ):
        self.root = root
        self.user = user
        self.logout_handler = logout_handler
        self.parent_window = parent_window
        self.current_tab = "main"
        self.nav_buttons = {}
        self._after_ids: list = []

        self.config_path = config_path
        self.config = config or ConfigManager.load_or_create_config(config_path=self.config_path)

        self.RESUME_DIR = Path(self.config.output_dir).expanduser()
        self.RESUME_DIR.mkdir(parents=True, exist_ok=True)

        self.db_client = None
        self._init_database_async()

        self.archive_manager = ArchiveManager(self.RESUME_DIR)
        self.notification_manager = None
        self.vacancy_task_manager = None
        self.parser_manager = None

        self.logout_helper = LogoutHelper(root, logout_handler, parent_window)

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._center_window()
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        self._schedule_notification_update()

    def _init_database_async(self):
        def init_db():
            try:
                self.db_client = DBClient(self.config.db)
                if self.db_client.connect():
                    self.notification_manager = NotificationManager(self.root, self.db_client, self.user.id)
                    self.vacancy_task_manager = VacancyTaskManager(self.root, self.db_client, self.user, self.notification_manager)
                    self.parser_manager = ParserManager(
                        self.root,
                        self.config,
                        self.db_client,
                        self.archive_manager,
                        config_path=self.config_path,
                    )

                    if hasattr(self, 'notification_badge'):
                        self.notification_manager.set_notification_badge(self.notification_badge)

                    if hasattr(self, 'parser_tab'):
                        self.parser_manager.set_parser_tab(self.parser_tab)
                    if hasattr(self, 'token_tab'):
                        self.parser_manager.set_token_tab(self.token_tab)

            except Exception as e:
                print(f"Error initializing database: {e}")

        thread = threading.Thread(target=init_db, daemon=True)
        thread.start()

    def _schedule_notification_update(self):
        after_id = self.root.after(1000, self._update_notification_count)
        self._after_ids.append(after_id)

    def _build_ui(self) -> None:
        self.root.title(f"HR Department - {self.user.full_name}")
        self.root.geometry("1200x700")
        self.root.resizable(True, True)
        UIHelper.set_root_background(self.root, "#eef2ff")

        self.container = ctk.CTkFrame(self.root, fg_color="transparent", corner_radius=0)
        self.container.pack(fill="both", expand=True)

        self._build_sidebar(self.container)
        self.main_area = ctk.CTkFrame(self.container, corner_radius=0, fg_color="#eef2ff")
        self.main_area.pack(fill="both", expand=True)

        self._build_header(self.main_area)
        self._build_content_area(self.main_area)

    def _build_sidebar(self, parent) -> None:
        """Build the sidebar navigation."""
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
            text="Панель менеджера",
            font=ctk.CTkFont(size=11),
            text_color="#a5b4fc",
        ).pack(anchor="w", pady=(4, 0))

        sep = ctk.CTkCanvas(inner, width=184, height=1, bg="#312e81", highlightthickness=0, bd=0)
        sep.pack(anchor="w", padx=20, pady=(20, 8))
        sep.create_rectangle(0, 0, 184, 1, fill="#6366f1", outline="")

        nav_frame = ctk.CTkFrame(inner, fg_color="transparent")
        nav_frame.pack(fill="x", padx=8)

        for key, label in [("parser", "Парсер"), ("vacancy_tasks", "Задачи от руководителя"), ("hiring_pipeline", "Воронка найма"), ("analytics", "Аналитика"), ("settings", "Настройки"), ("token", "Токен"), ("profile", "Профиль")]:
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
        """Toggle sidebar visibility."""
        if self.sidebar_visible:
            self.sidebar.place_forget()
            self.sidebar_visible = False
        else:
            self.sidebar.place(x=0, y=0, relheight=1.0)
            self.sidebar.lift()
            self.sidebar_visible = True

    def _build_header(self, parent) -> None:
        """Build the header with user info and notifications."""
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
        self.page_title = ctk.CTkLabel(title_block, text="Парсер", font=ctk.CTkFont(size=21, weight="bold"), text_color="#1e1b4b")
        self.page_title.pack(anchor="w")
        ctk.CTkLabel(
            title_block,
            text="Единая HR-панель управления",
            font=ctk.CTkFont(size=12),
            text_color="#6b7280",
        ).pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="#ffffff", corner_radius=14, border_width=1, border_color="#e5e7eb")
        right.pack(side="right", padx=0, pady=6)


        notification_frame = ctk.CTkFrame(right, fg_color="transparent", width=44, height=36)
        notification_frame.pack(side="left", padx=(12, 8), pady=8)
        notification_frame.pack_propagate(False)

        self.notification_btn = ctk.CTkButton(
            notification_frame, text="\U0001F514", command=self._show_notifications,
            width=44, height=36, font=ctk.CTkFont(size=16),
            corner_radius=8, fg_color="#f0f2f5", hover_color="#e5e7eb",
            text_color="#4f46e5"
        )
        self.notification_btn.pack(fill="both", expand=True)


        self.notification_badge = ctk.CTkLabel(
            notification_frame, text="0", font=ctk.CTkFont(size=10, weight="bold"),
            fg_color="#ef4444", text_color="#ffffff", corner_radius=9,
            width=18, height=18
        )
        self.notification_badge.place_forget()

        ctk.CTkLabel(right, text=self.user.full_name, font=ctk.CTkFont(size=12, weight="bold"), text_color="#4b5563").pack(side="left", padx=(0, 10), pady=8)
        ctk.CTkButton(
            right,
            text="Выход",
            command=self.logout_helper.handle_logout,
            width=90,
            height=34,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=10,
            fg_color="#ef4444",
            hover_color="#dc2626",
            text_color="#ffffff"
        ).pack(side="left", padx=(0, 12), pady=8)

    def _build_content_area(self, parent) -> None:
        """Build the main content area with tabs - optimized with lazy loading."""
        self.content_frame = ctk.CTkScrollableFrame(parent, fg_color="#ffffff", corner_radius=16, border_width=1, border_color="#e5e7eb", label_text="")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.tab_frames = {}
        self.tab_frames["parser"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["vacancy_tasks"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["hiring_pipeline"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["analytics"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["settings"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["token"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        self.tab_frames["profile"] = ctk.CTkFrame(self.content_frame, fg_color="transparent")


        self._build_parser_tab(self.tab_frames["parser"])


        self._built_tabs = set(["parser"])

        self._switch_tab("parser")

    def _build_parser_tab(self, parent):
        """Build the parser tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.parser_tab = ParserTab(
            legacy_frame,
            resume_dir=str(self.RESUME_DIR),
            on_start=self._start,
            on_stop=self._stop,
        )


        if self.parser_manager:
            self.parser_manager.set_parser_tab(self.parser_tab)

    def _build_settings_tab(self, parent):
        """Build the settings tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.settings_tab = SettingsTab(
            legacy_frame,
            config=self.config,
            on_save=self._on_settings_saved,
        )

    def _build_token_tab(self, parent):
        """Build the token tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.token_tab = TokenTab(
            legacy_frame,
            config=self.config,
            on_token_received=self._on_token_received,
        )


        if self.parser_manager:
            self.parser_manager.set_token_tab(self.token_tab)

    def _build_hiring_pipeline_tab(self, parent):
        """Build the hiring pipeline tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.hiring_pipeline_tab = HiringPipelineTab(
            legacy_frame,
            db_client=self.db_client,
            user_id=self.user.id,
            is_supervisor=getattr(self.user, 'is_supervisor', False),
            on_notification_refresh=self._update_notification_count,
        )

    def _build_analytics_tab(self, parent):
        """Build the analytics tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.analytics_tab = AnalyticsTab(
            legacy_frame,
            db_client=self.db_client,
            user_id=self.user.id,
            is_supervisor=getattr(self.user, 'is_supervisor', False),
        )

    def _build_profile_tab(self, parent):
        """Build the profile tab."""
        legacy_frame = tk.Frame(parent, bg="#ffffff")
        legacy_frame.pack(fill="both", expand=True)

        self.profile_tab = ProfileTab(
            legacy_frame,
            user=self.user,
            logout_callback=self.logout,
            db_client=self.db_client,
        )

    def _switch_tab(self, tab_name):
        """Switch between tabs with lazy loading."""
        self.current_tab = tab_name

        for frame in self.tab_frames.values():
            frame.pack_forget()

        self.tab_frames[tab_name].pack(fill="both", expand=True)


        if tab_name not in self._built_tabs:
            if tab_name == "vacancy_tasks" and self.vacancy_task_manager:
                self.vacancy_task_manager.build_vacancy_tasks_tab(self.tab_frames[tab_name])
            elif tab_name == "settings":
                self._build_settings_tab(self.tab_frames[tab_name])
                if hasattr(self, "settings_tab"):
                    self.settings_tab.refresh(self.config)
            elif tab_name == "token":
                self._build_token_tab(self.tab_frames[tab_name])
            elif tab_name == "hiring_pipeline" and self.db_client:
                self._build_hiring_pipeline_tab(self.tab_frames[tab_name])
            elif tab_name == "analytics" and self.db_client:
                self._build_analytics_tab(self.tab_frames[tab_name])
            elif tab_name == "profile" and self.db_client:
                self._build_profile_tab(self.tab_frames[tab_name])

            self._built_tabs.add(tab_name)


        if tab_name == "settings" and hasattr(self, "settings_tab"):
            self.settings_tab.refresh(self.config)


        for key, btn in self.nav_buttons.items():
            if key == tab_name:
                btn.configure(fg_color="#4f46e5", text_color="#ffffff")
            else:
                btn.configure(fg_color="transparent", text_color="#c7d2fe")


        titles = {"parser": "Парсер", "vacancy_tasks": "Задачи от руководителя", "hiring_pipeline": "Воронка найма", "analytics": "Аналитика", "settings": "Настройки", "token": "Генерация токена", "profile": "Профиль"}
        self.page_title.configure(text=titles.get(tab_name, ""))

    def _center_window(self) -> None:
        """Center the window on screen."""
        UIHelper.center_window(self.root)

    def _update_notification_count(self) -> None:
        """Update notification count - delegated to notification manager."""
        if self.notification_manager:
            self.notification_manager.update_notification_count()

    def _show_notifications(self) -> None:
        """Show notifications - delegated to notification manager."""
        if self.notification_manager:
            self.notification_manager.show_notifications()
        else:

            print("Notification manager not ready yet")

    def show(self) -> None:
        """Show the window."""
        self.root.deiconify()

    def hide(self) -> None:
        """Hide the window."""
        self.root.withdraw()

    def _start(self) -> None:
        """Start the parser - delegated to parser manager."""
        if self.parser_manager:
            self.parser_manager.start()

    def _stop(self) -> None:
        """Stop the parser - delegated to parser manager."""
        if self.parser_manager:
            self.parser_manager.stop()

    def _on_settings_saved(self, config: Config) -> None:
        """Handle settings save - delegated to settings helper."""
        self.config = config


        new_resume_dir = Path(config.output_dir).expanduser()
        new_resume_dir.mkdir(parents=True, exist_ok=True)
        self.RESUME_DIR = new_resume_dir


        SettingsHelper.on_settings_saved(
            config,
            self.parser_manager,
            self.RESUME_DIR,
            config_path=self.config_path,
        )


        if hasattr(self, 'parser_tab'):
            self.parser_tab.set_resume_dir(str(self.RESUME_DIR))
        if hasattr(self, "token_tab"):
            self.token_tab.refresh(self.config)

    def _on_token_received(self, access_token: str, refresh_token: str = "") -> None:
        """Handle token received - delegated to token helper."""
        TokenHelper.on_token_received(
            access_token,
            refresh_token,
            self.config,
            self.parser_manager,
            config_path=self.config_path,
        )
        if hasattr(self, "settings_tab"):
            self.settings_tab.refresh(self.config)

    def logout(self):
        """Public logout method - delegates to logout helper."""
        self.logout_helper._cleanup_and_logout()

    def _on_closing(self):
        """Handle window closing."""
        try:
            if self.parser_manager:
                self.parser_manager.cleanup_after_ids()
                self.parser_manager.stop()
            if self.db_client:
                self.db_client.disconnect()
        except Exception as e:
            print(f"Error during shutdown: {e}")
        finally:
            if self.logout_handler and callable(self.logout_handler):
                self.logout_handler()
            else:
                self.root.destroy()
