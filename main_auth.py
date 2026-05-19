from __future__ import annotations

import sys
import tkinter as tk
from tkinterdnd2 import TkinterDnD
from pathlib import Path

from app.auth_service import User
from app.config import Config
from app.utils import ensure_exit
from ui.auth_window_modern import AuthWindow
from ui.app_window import AppWindow
from ui.admin_window import AdminWindow
from ui.manager_window import ManagerWindow
from ui.visor_window import VisorWindow


if getattr(sys, "frozen", False):
    _BASE_DIR = Path(sys.executable).parent
else:
    _BASE_DIR = Path(__file__).resolve().parent

_CONFIG_PATH = _BASE_DIR / "config.json"


@ensure_exit
def main() -> None:
    try:
        root = TkinterDnD.Tk()
        config = Config.load(_CONFIG_PATH)

        auth_window = AuthWindow(root, config)

        app_window = None
        admin_window = None
        manager_window = None
        visor_window = None

        def on_auth_success(user: User) -> None:
            nonlocal app_window, admin_window, manager_window, visor_window

            if user.role_name == "менеджер":
                def logout_handler():
                    app_window = None
                    auth_window.show()

                app_window = AppWindow(tk.Toplevel(), user, config, logout_handler)
                app_window.show()
                auth_window.hide()
            elif user.role_name == "админ":
                def logout_handler():
                    admin_window = None
                    auth_window.show()

                admin_window = AdminWindow(tk.Toplevel(), user, config)

                admin_window.logout = logout_handler
                admin_window.show()
                auth_window.hide()
            elif user.role_name == "руководитель":
                visor_window = VisorWindow(tk.Toplevel(), user)
                visor_window.show()
            else:
                tk.messagebox.showerror("Ошибка", f"Неизвестная роль: {user.role_name}")
                auth_window.show()
                return

        auth_window.on_success = on_auth_success

        def on_closing():
            try:
                if admin_window and hasattr(admin_window, 'db_client'):
                    admin_window.db_client.force_disconnect()
                if app_window and hasattr(app_window, 'db_client'):
                    app_window.db_client.force_disconnect()
                if app_window:
                    app_window.root.destroy()
                if admin_window:
                    admin_window.root.destroy()
                if manager_window:
                    manager_window.root.destroy()
                if visor_window:
                    visor_window.root.destroy()
                root.destroy()
                root.quit()

            except Exception as e:
                print(f"Error during cleanup: {e}")
                import sys
                sys.exit(0)

        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()

    except Exception as e:
        print(f"Fatal error: {e}")
        import sys
        sys.exit(1)


if __name__ == "__main__":
    main()
