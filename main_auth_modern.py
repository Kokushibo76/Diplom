from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox
from pathlib import Path
import customtkinter as ctk

from app.auth_service import User, AuthService
from app.db_client import DBClient
from app.config import Config
from app.utils import ensure_exit
from ui.admin_window_modern import AdminWindowModern as AdminWindow
from ui.manager_window import ManagerWindow
from ui.visor_window import VisorWindow


if getattr(sys, "frozen", False):
    _BASE_DIR = Path(sys.executable).parent
else:
    _BASE_DIR = Path(__file__).resolve().parent

_CONFIG_PATH = _BASE_DIR / "config.json"


def main() -> None:
    try:
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        root = ctk.CTk()
        root.title("Авторизация")
        root.geometry("680x620")
        root.resizable(False, False)
        root.configure(fg_color="#f0f2f5")

        config = Config.load(_CONFIG_PATH)
        auth_service = AuthService(config.db)
        db_client = DBClient(config.db)

        container = ctk.CTkFrame(root, fg_color="transparent", corner_radius=0)
        container.pack(fill="both", expand=True)

        left_panel = ctk.CTkFrame(container, width=260, corner_radius=0, fg_color="#4f46e5")
        left_panel.pack(side="left", fill="y")
        left_panel.pack_propagate(False)

        left_inner = ctk.CTkFrame(left_panel, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=28, pady=28)

        ctk.CTkLabel(left_inner, text="HR", font=ctk.CTkFont(size=44, weight="bold"), text_color="#ffffff").pack(anchor="w", pady=(20, 0))
        ctk.CTkLabel(left_inner, text="Department", font=ctk.CTkFont(size=22, weight="bold"), text_color="#c7d2fe").pack(anchor="w", pady=(0, 30))
        ctk.CTkLabel(left_inner, text="Система управления\nперсоналом", font=ctk.CTkFont(size=13), text_color="#a5b4fc", justify="left").pack(anchor="w", pady=(0, 40))

        decor = ctk.CTkCanvas(left_inner, width=80, height=4, bg="#4f46e5", highlightthickness=0, bd=0)
        decor.pack(anchor="w", pady=(0, 20))
        decor.create_rectangle(0, 0, 80, 4, fill="#818cf8", outline="")

        ctk.CTkLabel(left_inner, text="v2.0", font=ctk.CTkFont(size=11), text_color="#818cf8").pack(anchor="w", side="bottom")

        right_panel = ctk.CTkFrame(container, corner_radius=0, fg_color="#ffffff")
        right_panel.pack(side="left", fill="both", expand=True)

        form = ctk.CTkFrame(right_panel, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=36, pady=36)

        ctk.CTkLabel(form, text="Вход в систему", font=ctk.CTkFont(size=22, weight="bold"), text_color="#1e1b4b").pack(anchor="w", pady=(0, 6))
        ctk.CTkLabel(form, text="Введите данные для авторизации", font=ctk.CTkFont(size=13), text_color="#6b7280").pack(anchor="w", pady=(0, 36))

        ctk.CTkLabel(form, text="Логин", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151", anchor="w").pack(anchor="w", pady=(0, 6))

        login_entry = ctk.CTkEntry(form, placeholder_text="Введите логин", width=320, height=42, font=ctk.CTkFont(size=14), corner_radius=8, border_color="#d1d5db", fg_color="#f9fafb")
        login_entry.pack(anchor="w", pady=(0, 18))

        ctk.CTkLabel(form, text="Пароль", font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151", anchor="w").pack(anchor="w", pady=(0, 6))

        password_frame = ctk.CTkFrame(form, fg_color="transparent")
        password_frame.pack(anchor="w", pady=(0, 6))

        _password_visible = [False]

        password_entry = ctk.CTkEntry(password_frame, placeholder_text="Введите пароль", show="*", width=272, height=42, font=ctk.CTkFont(size=14), corner_radius=8, border_color="#d1d5db", fg_color="#f9fafb")
        password_entry.pack(side="left", padx=(0, 6))

        toggle_btn = ctk.CTkButton(password_frame, width=42, height=42, corner_radius=8, fg_color="#e5e7eb", hover_color="#d1d5db", text_color="#6b7280", font=ctk.CTkFont(size=18), text="\u25CF", command=lambda: toggle_password())
        toggle_btn.pack(side="left")

        error_label = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12), text_color="#ef4444", anchor="w")
        error_label.pack(anchor="w", pady=(4, 4))

        remember_var = ctk.BooleanVar()
        ctk.CTkCheckBox(form, text="Запомнить меня", variable=remember_var, font=ctk.CTkFont(size=13), text_color="#6b7280", checkbox_width=18, checkbox_height=18, corner_radius=4, fg_color="#4f46e5", hover_color="#4338ca", border_color="#d1d5db").pack(anchor="w", pady=(8, 24))

        login_button = ctk.CTkButton(form, text="Войти", command=lambda: login(), width=320, height=56, font=ctk.CTkFont(size=16, weight="bold"), corner_radius=10, fg_color="#4f46e5", hover_color="#4338ca", text_color="#ffffff")
        login_button.pack(anchor="w")

        register_button = ctk.CTkButton(
            form,
            text="Регистрация",
            command=lambda: open_registration_window(),
            width=320,
            height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
        )
        register_button.pack(anchor="w", pady=(12, 8))

        recovery_button = ctk.CTkButton(
            form,
            text="Восстановить пароль",
            command=lambda: open_recovery_window(),
            width=320,
            height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
            fg_color="#e5e7eb",
            hover_color="#d1d5db",
            text_color="#374151",
        )
        recovery_button.pack(anchor="w", pady=(0, 12))

        registration_window = [None]
        recovery_window = [None]

        def toggle_password():
            _password_visible[0] = not _password_visible[0]
            if _password_visible[0]:
                password_entry.configure(show="")
                toggle_btn.configure(text="\u25CB")
            else:
                password_entry.configure(show="*")
                toggle_btn.configure(text="\u25CF")

        def login():
            login_text = login_entry.get().strip()
            password_text = password_entry.get().strip()

            error_label.configure(text="")

            if not login_text or not password_text:
                error_label.configure(text="Заполните все поля")
                return

            print(f"[DEBUG] Attempting login for: {login_text}")
            user = auth_service.authenticate(login_text, password_text)
            print(f"[DEBUG] Auth result: {user}")

            if user:
                print(f"[DEBUG] User authenticated successfully, role: {user.role_name}")
                root.withdraw()
                open_main_app(user)
            else:
                print("[DEBUG] Authentication failed")
                error_label.configure(text="Неверный логин или пароль")
                password_entry.delete(0, tk.END)
                password_entry.focus()

        def open_registration_window():
            if registration_window[0] and registration_window[0].winfo_exists():
                registration_window[0].lift()
                registration_window[0].focus_force()
                return

            win = ctk.CTkToplevel(root)
            registration_window[0] = win
            win.title("Заявка на регистрацию")
            win.geometry("520x640")
            win.resizable(False, False)
            win.configure(fg_color="#f9fafb")
            win.transient(root)
            win.grab_set()

            form_reg = ctk.CTkScrollableFrame(win, fg_color="transparent")
            form_reg.pack(fill="both", expand=True, padx=18, pady=18)

            ctk.CTkLabel(form_reg, text="Заявка на регистрацию", font=ctk.CTkFont(size=22, weight="bold"), text_color="#1e1b4b").pack(anchor="w", pady=(0, 6))
            ctk.CTkLabel(form_reg, text="После отправки заявки администратор примет решение", font=ctk.CTkFont(size=13), text_color="#6b7280").pack(anchor="w", pady=(0, 18))

            fields = [
                ("Фамилия", "last_name"),
                ("Имя", "first_name"),
                ("Отчество", "middle_name"),
                ("Телефон", "phone"),
                ("Email", "email"),
                ("Логин", "login"),
                ("Пароль", "password"),
                ("Подтверждение пароля", "password_confirm"),
            ]
            entries = {}
            for label_text, key in fields:
                ctk.CTkLabel(form_reg, text=label_text, font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(0, 4))
                entry = ctk.CTkEntry(
                    form_reg,
                    width=460,
                    height=40,
                    corner_radius=8,
                    fg_color="#ffffff",
                    border_color="#d1d5db",
                    show="*" if "password" in key else "",
                )
                entry.pack(anchor="w", pady=(0, 12))
                entries[key] = entry

            status_label = ctk.CTkLabel(form_reg, text="", font=ctk.CTkFont(size=12), text_color="#ef4444")
            status_label.pack(anchor="w", pady=(0, 10))

            row = ctk.CTkFrame(form_reg, fg_color="transparent")
            row.pack(fill="x")

            def close_registration():
                if registration_window[0] and registration_window[0].winfo_exists():
                    registration_window[0].destroy()
                    registration_window[0] = None

            def submit_registration():
                status_label.configure(text="")
                data = {k: w.get().strip() for k, w in entries.items()}
                required = ["last_name", "first_name", "phone", "email", "login", "password", "password_confirm"]
                if any(not data[k] for k in required):
                    status_label.configure(text="Заполните обязательные поля")
                    return
                if data["password"] != data["password_confirm"]:
                    status_label.configure(text="Пароли не совпадают")
                    return
                if len(data["password"]) < 6:
                    status_label.configure(text="Пароль должен быть не менее 6 символов")
                    return

                if not db_client.connect():
                    status_label.configure(text="Нет подключения к базе данных")
                    return
                try:
                    created = db_client.create_registration_request(
                        last_name=data["last_name"],
                        first_name=data["first_name"],
                        middle_name=data["middle_name"],
                        phone=data["phone"],
                        email=data["email"],
                        login=data["login"],
                        password=data["password"],
                    )
                finally:
                    db_client.disconnect()

                if created:
                    messagebox.showinfo("Заявка отправлена", "Заявка отправлена администратору. Ожидайте подтверждения.")
                    close_registration()
                else:
                    status_label.configure(text="Не удалось отправить заявку. Проверьте логин/email.")

            ctk.CTkButton(
                row,
                text="Отправить заявку",
                command=submit_registration,
                width=220,
                height=42,
                corner_radius=10,
                fg_color="#4f46e5",
                hover_color="#4338ca",
                text_color="#ffffff",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left")
            ctk.CTkButton(
                row,
                text="Отмена",
                command=close_registration,
                width=120,
                height=42,
                corner_radius=10,
                fg_color="#e5e7eb",
                hover_color="#d1d5db",
                text_color="#374151",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left", padx=(8, 0))

        def open_recovery_window():
            if recovery_window[0] and recovery_window[0].winfo_exists():
                recovery_window[0].lift()
                recovery_window[0].focus_force()
                return

            win = ctk.CTkToplevel(root)
            recovery_window[0] = win
            win.title("Восстановление пароля")
            win.geometry("480x520")
            win.resizable(False, False)
            win.configure(fg_color="#f9fafb")
            win.transient(root)
            win.grab_set()

            form_rec = ctk.CTkScrollableFrame(win, fg_color="transparent")
            form_rec.pack(fill="both", expand=True, padx=18, pady=18)

            ctk.CTkLabel(form_rec, text="Восстановление пароля", font=ctk.CTkFont(size=22, weight="bold"), text_color="#1e1b4b").pack(anchor="w", pady=(0, 6))
            ctk.CTkLabel(form_rec, text="После отправки заявки администратор примет решение", font=ctk.CTkFont(size=13), text_color="#6b7280").pack(anchor="w", pady=(0, 18))

            fields = [
                ("Логин", "login"),
                ("Email", "email"),
                ("Новый пароль", "new_password"),
                ("Подтверждение пароля", "password_confirm"),
            ]
            entries = {}
            for label_text, key in fields:
                ctk.CTkLabel(form_rec, text=label_text, font=ctk.CTkFont(size=13, weight="bold"), text_color="#374151").pack(anchor="w", pady=(0, 4))
                entry = ctk.CTkEntry(
                    form_rec,
                    width=420,
                    height=40,
                    corner_radius=8,
                    fg_color="#ffffff",
                    border_color="#d1d5db",
                    show="*" if "password" in key else "",
                )
                entry.pack(anchor="w", pady=(0, 12))
                entries[key] = entry

            status_label = ctk.CTkLabel(form_rec, text="", font=ctk.CTkFont(size=12), text_color="#ef4444")
            status_label.pack(anchor="w", pady=(0, 10))

            row = ctk.CTkFrame(form_rec, fg_color="transparent")
            row.pack(fill="x")

            def close_recovery():
                if recovery_window[0] and recovery_window[0].winfo_exists():
                    recovery_window[0].destroy()
                    recovery_window[0] = None

            def submit_recovery():
                status_label.configure(text="")
                data = {k: w.get().strip() for k, w in entries.items()}
                required = ["login", "email", "new_password", "password_confirm"]
                if any(not data[k] for k in required):
                    status_label.configure(text="Заполните все поля")
                    return
                if data["new_password"] != data["password_confirm"]:
                    status_label.configure(text="Пароли не совпадают")
                    return
                if len(data["new_password"]) < 6:
                    status_label.configure(text="Пароль должен быть не менее 6 символов")
                    return

                if not db_client.connect():
                    status_label.configure(text="Нет подключения к базе данных")
                    return
                try:
                    created = db_client.create_password_recovery_request(
                        login=data["login"],
                        email=data["email"],
                        new_password=data["new_password"],
                    )
                finally:
                    db_client.disconnect()

                if created:
                    messagebox.showinfo("Заявка отправлена", "Заявка на восстановление пароля отправлена администратору. Ожидайте рассмотрения.")
                    close_recovery()
                else:
                    status_label.configure(text="Не удалось отправить заявку. Проверьте логин/email.")

            ctk.CTkButton(
                row,
                text="Отправить заявку",
                command=submit_recovery,
                width=220,
                height=42,
                corner_radius=10,
                fg_color="#4f46e5",
                hover_color="#4338ca",
                text_color="#ffffff",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left")
            ctk.CTkButton(
                row,
                text="Отмена",
                command=close_recovery,
                width=120,
                height=42,
                corner_radius=10,
                fg_color="#e5e7eb",
                hover_color="#d1d5db",
                text_color="#374151",
                font=ctk.CTkFont(size=14, weight="bold"),
            ).pack(side="left", padx=(8, 0))

        def open_main_app(user: User):
            try:
                print(f"[DEBUG] Opening main app for role: {user.role_name}")
                if user.role_name == "менеджер":
                    print("[DEBUG] Creating manager window...")
                    main_root = ctk.CTk()
                    main_root.title("HR Department - Менеджер")
                    main_root.geometry("1200x700")
                    main_root.resizable(True, True)

                    root.withdraw()

                    def logout_handler():

                        try:
                            for after_id in main_root.tk.call('after', 'info'):
                                try:
                                    main_root.after_cancel(after_id)
                                except Exception:
                                    pass
                        except Exception:
                            pass

                        try:
                            main_root.withdraw()
                        except Exception:
                            pass
                        try:
                            main_root.quit()
                        except Exception:
                            pass
                        try:
                            main_root.destroy()
                        except Exception:
                            pass

                        root.deiconify()
                        login_entry.delete(0, tk.END)
                        password_entry.delete(0, tk.END)
                        login_entry.focus()

                    manager_window = ManagerWindow(
                        main_root,
                        user,
                        config,
                        logout_handler,
                        config_path=_CONFIG_PATH,
                    )
                    print("[DEBUG] Showing manager window...")
                    manager_window.show()
                    print("[DEBUG] Starting mainloop...")
                    main_root.mainloop()

                elif user.role_name == "админ":
                    print("[DEBUG] Creating admin window...")
                    main_root = tk.Tk()
                    main_root.title("HHru Redux - Админ")

                    def admin_logout_handler():

                        try:
                            for after_id in main_root.tk.call('after', 'info'):
                                try:
                                    main_root.after_cancel(after_id)
                                except Exception:
                                    pass
                        except Exception:
                            pass

                        try:
                            main_root.withdraw()
                        except Exception:
                            pass
                        try:
                            main_root.quit()
                        except Exception:
                            pass
                        try:
                            main_root.destroy()
                        except Exception:
                            pass

                        root.deiconify()
                        login_entry.delete(0, tk.END)
                        password_entry.delete(0, tk.END)
                        login_entry.focus()

                    admin_window = AdminWindow(main_root, user, config)
                    admin_window.logout_handler = admin_logout_handler
                    print("[DEBUG] Showing admin window...")
                    admin_window.show()
                    print("[DEBUG] Starting mainloop...")
                    main_root.mainloop()

                elif user.role_name == "руководитель":
                    print("[DEBUG] Creating supervisor window...")
                    main_root = ctk.CTk()
                    main_root.title("HR Department - Руководитель")
                    main_root.geometry("1200x700")
                    main_root.resizable(True, True)

                    root.withdraw()

                    def visor_logout_handler():

                        try:
                            for after_id in main_root.tk.call('after', 'info'):
                                try:
                                    main_root.after_cancel(after_id)
                                except Exception:
                                    pass
                        except Exception:
                            pass

                        try:
                            main_root.withdraw()
                        except Exception:
                            pass
                        try:
                            main_root.quit()
                        except Exception:
                            pass
                        try:
                            main_root.destroy()
                        except Exception:
                            pass

                        root.deiconify()
                        login_entry.delete(0, tk.END)
                        password_entry.delete(0, tk.END)
                        login_entry.focus()

                    visor_window = VisorWindow(main_root, user, config, visor_logout_handler)
                    print("[DEBUG] Showing supervisor window...")
                    visor_window.show()
                    print("[DEBUG] Starting mainloop...")
                    main_root.mainloop()

                else:
                    print(f"[DEBUG] Unknown role: {user.role_name}")
                    messagebox.showerror("Ошибка", f"Неизвестная роль: {user.role_name}")
                    root.deiconify()
                    login_entry.delete(0, tk.END)
                    password_entry.delete(0, tk.END)
                    login_entry.focus()

            except Exception as e:
                print(f"[DEBUG] Exception in open_main_app: {e}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("Ошибка", f"Ошибка при запуске основного приложения: {e}")
                root.deiconify()
                login_entry.delete(0, tk.END)
                password_entry.delete(0, tk.END)
                login_entry.focus()

        root.bind("<Return>", lambda e: login())
        login_entry.focus()

        def on_closing():
            try:
                root.quit()
                root.destroy()
            except Exception:
                sys.exit(0)

        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()

    except Exception as e:
        print(f"Fatal error: {e}")
        import sys
        sys.exit(1)


if __name__ == "__main__":
    main()
