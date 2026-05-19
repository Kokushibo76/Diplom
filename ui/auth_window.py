from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
import ctypes
import math

from app.auth_service import AuthService
from app.config import Config
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry
from ui.styles import apply as apply_styles


class AuthWindow:

    def __init__(self, root: tk.Tk, config: Config):
        self.root = root
        self.config = config
        self.auth_service = AuthService(config.db)
        self.on_success: Optional[Callable] = None
        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._drag_enabled = False

        self._build_ui()
        self._center_window()
        self._apply_rounded_corners(12)
        self._bind_window_drag()

    def _build_ui(self) -> None:
        self.root.title("Авторизация")
        self.root.geometry("360x400")
        self.root.configure(bg="#ffffff")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)

        style = ttk.Style()
        apply_styles(style)


        self._create_title_bar()


        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=40, pady=(20, 40))


        icon_canvas = tk.Canvas(
            main_frame,
            width=40,
            height=40,
            bg="#ffffff",
            highlightthickness=0,
            bd=0
        )
        icon_canvas.pack(pady=(0, 30))


        icon_canvas.create_oval(5, 5, 35, 35, fill="#000000", outline="")
        icon_canvas.create_oval(17, 17, 23, 23, fill="#ffffff", outline="")

        ttk.Label(
            main_frame,
            text="Вход",
            font=("Segoe UI", 24, "normal"),
            foreground="#000000",
            background="#ffffff",
        ).pack(pady=(0, 40))

        ttk.Label(
            main_frame,
            text="Email",
            font=("Segoe UI", 12),
            background="#ffffff",
            foreground="#666666",
        ).pack(anchor="w", pady=(0, 8))

        self.login_var = tk.StringVar()
        self.login_entry = RoundedEntry(main_frame, textvariable=self.login_var, width_chars=25)
        self.login_entry.pack(fill=tk.X, pady=(0, 20))

        ttk.Label(
            main_frame,
            text="Пароль",
            font=("Segoe UI", 12),
            background="#ffffff",
            foreground="#666666",
        ).pack(anchor="w", pady=(0, 8))

        self.password_var = tk.StringVar()
        self.password_entry = RoundedEntry(main_frame, textvariable=self.password_var, width_chars=25, show="*")
        self.password_entry.pack(fill=tk.X, pady=(0, 30))

        self.login_btn = RoundedButton(
            main_frame,
            text="Войти",
            command=self._login,
            width=280,
            height=50,
            radius=8,
            bg_color="#000000",
            hover_color="#333333",
            border_color="#000000",
            text_color="#ffffff",
            font=("Segoe UI", 14, "normal")
        )
        self.login_btn.pack(pady=10)

        self.root.bind("<Return>", lambda e: self._login())
        self.login_entry.entry.focus()

    def _center_window(self) -> None:
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (360 // 2)
        y = (self.root.winfo_screenheight() // 2) - (400 // 2)
        self.root.geometry(f"360x400+{x}+{y}")

    def _login(self) -> None:
        login = self.login_var.get().strip()
        password = self.password_var.get().strip()

        if not login or not password:
            messagebox.showerror("Ошибка", "Заполните все поля")
            return

        user = self.auth_service.authenticate(login, password)

        if user:
            self.root.withdraw()
            if self.on_success:
                self.on_success(user)
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")
            self.password_var.set("")
            self.password_entry.entry.focus()

    def show(self) -> None:
        self._clear_fields()
        self.root.deiconify()

    def _clear_fields(self) -> None:
        self.login_var.set("")
        self.password_var.set("")
        self.login_entry.entry.focus()

    def hide(self) -> None:
        self.root.withdraw()

    def _apply_rounded_corners(self, radius: int) -> None:
        try:
            hwnd = self.root.winfo_id()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius, radius)
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
        except Exception:
            pass

    def _create_title_bar(self) -> None:
        """Создает строку заголовка с кнопками управления"""
        title_bar = tk.Frame(
            self.root,
            bg="#f8f9fa",
            height=40
        )
        title_bar.pack(fill=tk.X)
        title_bar.pack_propagate(False)


        title_label = tk.Label(
            title_bar,
            text="Авторизация",
            bg="#f8f9fa",
            fg="#333333",
            font=("Segoe UI", 10),
            cursor="fleur"
        )
        title_label.pack(side=tk.LEFT, padx=15, pady=10)


        controls_frame = tk.Frame(title_bar, bg="#f8f9fa")
        controls_frame.pack(side=tk.RIGHT, padx=10)


        self.minimize_btn = tk.Canvas(
            controls_frame,
            width=30,
            height=30,
            bg="#f8f9fa",
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )
        self.minimize_btn.pack(side=tk.LEFT, padx=2)
        self._draw_minimize_button()
        self.minimize_btn.bind("<Button-1>", lambda _e: self._minimize_window())
        self.minimize_btn.bind("<Enter>", lambda _e: self._draw_minimize_button(hover=True))
        self.minimize_btn.bind("<Leave>", lambda _e: self._draw_minimize_button(hover=False))


        self.close_btn = tk.Canvas(
            controls_frame,
            width=30,
            height=30,
            bg="#f8f9fa",
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )
        self.close_btn.pack(side=tk.LEFT, padx=2)
        self._draw_close_button()
        self.close_btn.bind("<Button-1>", lambda _e: self._close_window())
        self.close_btn.bind("<Enter>", lambda _e: self._draw_close_button(hover=True))
        self.close_btn.bind("<Leave>", lambda _e: self._draw_close_button(hover=False))


        title_bar.bind("<ButtonPress-1>", self._start_window_drag)
        title_bar.bind("<B1-Motion>", self._on_window_drag)
        title_bar.bind("<ButtonRelease-1>", self._stop_window_drag)
        title_label.bind("<ButtonPress-1>", self._start_window_drag)
        title_label.bind("<B1-Motion>", self._on_window_drag)
        title_label.bind("<ButtonRelease-1>", self._stop_window_drag)

    def _draw_close_button(self, hover: bool = False) -> None:
        c = self.close_btn
        c.delete("all")
        w = 30
        h = 30


        if hover:
            c.create_rectangle(2, 2, w-2, h-2, fill="#e81123", outline="")
            line_color = "#ffffff"
        else:
            line_color = "#666666"


        margin = 10
        c.create_line(margin, margin, w-margin, h-margin, fill=line_color, width=1)
        c.create_line(w-margin, margin, margin, h-margin, fill=line_color, width=1)

    def _close_window(self) -> None:
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            import sys
            sys.exit(0)

    def _bind_window_drag(self) -> None:

        pass

    def _start_window_drag(self, event) -> None:
        if event.widget in {self.close_btn, self.minimize_btn}:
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

    def _draw_minimize_button(self, hover: bool = False) -> None:
        c = self.minimize_btn
        c.delete("all")
        w = 30
        h = 30


        if hover:
            c.create_rectangle(2, 2, w-2, h-2, fill="#e5e5e5", outline="")


        margin = 10
        c.create_line(margin, h//2, w-margin, h//2, fill="#666666", width=1)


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

        pass
