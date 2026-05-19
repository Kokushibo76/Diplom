import tkinter as tk
from tkinter import messagebox
from pathlib import Path
from dataclasses import fields as dc_fields
from app.config import Config
from app.db_client import DBClient


SETTINGS_KEY = "manager_config_v1"


class ConfigManager:
    

    @staticmethod
    def _build_local_config(config_path: Path) -> Config:
        
        example_path = config_path.parent / "config.example.json"

        cfg = Config.load(example_path) if example_path.exists() else Config()
        if config_path.exists():
            actual = Config.load(config_path)
            cfg.filters = actual.filters
            for f in dc_fields(cfg):
                if f.name == "filters":
                    continue
                if getattr(actual, f.name):
                    setattr(cfg, f.name, getattr(actual, f.name))
        return cfg

    @staticmethod
    def _load_from_db_or_migrate(local_cfg: Config) -> Config:
        
        db_client = DBClient(local_cfg.db)
        if not db_client.connect():
            return local_cfg
        try:
            payload = db_client.get_app_settings(SETTINGS_KEY)
            if payload:
                db_cfg = Config.from_dict(payload)

                db_cfg.db = local_cfg.db
                return db_cfg

            db_client.save_app_settings(SETTINGS_KEY, local_cfg.to_dict())
            return local_cfg
        finally:
            db_client.disconnect()

    @staticmethod
    def load_or_create_config(config_path: Path = None) -> Config:
        
        if config_path is None:
            config_path = Path(__file__).resolve().parent.parent / "config.json"

        local_cfg = ConfigManager._build_local_config(config_path)
        cfg = ConfigManager._load_from_db_or_migrate(local_cfg)

        cfg.save(config_path)
        return cfg

    @staticmethod
    def persist_config(config: Config, config_path: Path = None) -> None:
        
        if config_path is None:
            config_path = Path(__file__).resolve().parent.parent / "config.json"

        print("[SETTINGS] Persist requested")
        print(f"[SETTINGS] Target config path: {config_path.resolve()}")
        print(
            "[SETTINGS] Payload snapshot: "
            f"employer_id={config.employer_id!r}, "
            f"scan_time={config.scan_time!r}, "
            f"repeat_interval_minutes={config.repeat_interval_minutes!r}, "
            f"output_dir={config.output_dir!r}, "
            f"debug_mode={config.debug_mode!r}, "
            f"cities={list(config.filters.cities)!r}, "
            f"work_formats={list(config.filters.work_formats)!r}, "
            f"employment_types={list(config.filters.employment_types)!r}, "
            f"download_viewed_vacancies={config.filters.download_viewed_vacancies!r}"
        )

        db_saved = False
        db_client = DBClient(config.db)
        if db_client.connect():
            try:
                db_saved = db_client.save_app_settings(SETTINGS_KEY, config.to_dict())
                print(f"[SETTINGS] DB save status: {db_saved}")
            finally:
                db_client.disconnect()
        else:
            print("[SETTINGS] DB save status: False (DB connection failed)")


        config.save(config_path)
        print("[SETTINGS] Local file save status: True")
        if not db_saved:
            print("Warning: config saved locally, DB storage unavailable.")


class UIHelper:
    

    @staticmethod
    def center_window(root: tk.Tk, width: int = 1200, height: int = 700) -> None:
        
        root.update_idletasks()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f"{width}x{height}+{x}+{y}")

    @staticmethod
    def set_root_background(root: tk.Tk, color: str) -> None:
        
        try:
            root.configure(fg_color=color)
        except tk.TclError:
            root.configure(bg=color)


class LogoutHelper:
    

    def __init__(self, root: tk.Tk, logout_handler=None, parent_window=None):
        self.root = root
        self.logout_handler = logout_handler
        self.parent_window = parent_window
        self._is_logout_dialog_open = False

    def handle_logout(self, event=None):
        
        if self._is_logout_dialog_open:
            return
        self._is_logout_dialog_open = True
        self._show_logout_dialog()

    def _show_logout_dialog(self):
        
        import customtkinter as ctk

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
        
        try:
            self.root.withdraw()
        except Exception:
            pass


        if self.parent_window:
            try:
                self.parent_window.logout()
            except Exception as e:
                print(f"Error in parent window logout: {e}")
        else:
            self._perform_logout()

    def _perform_logout(self):
        
        try:
            if self.logout_handler and callable(self.logout_handler):
                self.logout_handler()
        except Exception as e:
            print(f"Error in logout handler: {e}")
        try:
            self.root.destroy()
        except Exception:
            pass


class SettingsHelper:
    

    @staticmethod
    def on_settings_saved(config: Config, parser_manager=None, resume_dir=None, config_path: Path = None) -> None:
        
        print("[SETTINGS] on_settings_saved called")
        ConfigManager.persist_config(config, config_path=config_path)


        if parser_manager:
            parser_manager.config = config
            parser_manager.scheduler.scan_time = config.scan_time
            parser_manager.scheduler.repeat_interval_minutes = config.repeat_interval_minutes
            if getattr(parser_manager.scheduler, "running", False):
                parser_manager._start_wait_countdown()


class TokenHelper:
    

    @staticmethod
    def on_token_received(
        access_token: str,
        refresh_token: str,
        config: Config,
        parser_manager=None,
        config_path: Path = None,
    ) -> None:
        
        config.hh_token = access_token
        if refresh_token:
            config.refresh_token = refresh_token
        ConfigManager.persist_config(config, config_path=config_path)


        if parser_manager and hasattr(parser_manager, 'token_tab'):
            parser_manager.token_tab.update_token_display(access_token)
