from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from app.config import Config
from ui.rounded_button import RoundedButton
from ui.rounded_entry import RoundedEntry


BORDER_GRAY = "#e2e8e6"


class SmtpTab:

    def __init__(
        self,
        parent: tk.Widget,
        config: Config,
        on_save: Callable[[Config], None],
    ):
        self._config = config
        self._on_save = on_save
        self._vars: dict[str, tk.StringVar] = {}
        self._entries: dict[str, RoundedEntry] = {}
        self._enabled_var = tk.BooleanVar(value=bool(config.smtp.enabled))
        self._rounded_buttons: list[RoundedButton] = []
        self._build(parent)

    def _build(self, parent: tk.Widget) -> None:
        parent_bg = parent.cget("bg") if hasattr(parent, "cget") else "#f0f2f5"
        body = tk.Frame(parent, bg=parent_bg)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(6, 10))
        body.columnconfigure(1, weight=1)

        info_btn = tk.Canvas(body, width=20, height=20, highlightthickness=0, cursor="hand2")
        info_btn.place(relx=1.0, rely=0.0, x=-25, y=10, anchor="ne")

        info_btn.create_oval(2, 2, 18, 18, fill="#ffffff", outline="#cccccc", width=1)
        info_btn.create_text(10, 10, text="i", font=("Segoe UI", 10, "bold"), fill="#666666")

        self._create_tooltip(info_btn,
            "• Для Gmail используйте 'Пароль приложения' вместо обычного пароля\n"
            "• Включите 2FA в Gmail и создайте пароль приложения\n"
            "• Email будет отправляться автоматически после завершения парсинга\n"
            "• В теме письма будет указана дата и время формирования архива"
        )

        self._row(body, 1, "SMTP сервер", "smtp_server", width=40)
        self._row(body, 2, "Порт SMTP", "smtp_port", width=40)
        self._row(body, 3, "Email отправителя", "email_from", width=40)
        self._row(body, 4, "Пароль приложения", "email_pass", width=40, show="*")
        self._row(body, 5, "Email получателя", "email_to", width=40)

        body_bg = body.cget("bg")
        tk.Checkbutton(
            body,
            text="Включить отправку email с ZIP архивом резюме",
            variable=self._enabled_var,
            command=self._on_enabled_toggle,
            bg=body_bg,
            fg="#374151",
            font=("Segoe UI", 10),
            selectcolor=body_bg,
        ).grid(row=6, column=0, columnspan=2, sticky="w", padx=10, pady=(20, 10))

        self._on_enabled_toggle()

    def _row(
        self,
        frame: tk.Frame,
        row: int,
        label: str,
        key: str,
        width: int = 30,
        show: str | None = None,
    ) -> RoundedEntry:
        frame_bg = frame.cget("bg")
        tk.Label(frame, text=f"{label}:", bg=frame_bg, fg="#374151", font=("Segoe UI", 10)).grid(row=row, column=0, sticky="w", padx=10, pady=6)
        var = tk.StringVar(value=self._get_value(key))
        self._vars[key] = var
        entry = RoundedEntry(frame, textvariable=var, width_chars=width, show=show or "")
        entry.grid(row=row, column=1, padx=10, pady=8, sticky="ew")
        self._entries[key] = entry
        self._bind_clipboard(entry.entry)
        return entry

    @staticmethod
    def _bind_clipboard(entry: tk.Entry) -> None:
        def _copy(_=None):
            entry.event_generate("<<Copy>>")
            return "break"

        def _cut(_=None):
            entry.event_generate("<<Cut>>")
            return "break"

        def _paste(_=None):
            entry.event_generate("<<Paste>>")
            return "break"

        def _delete(_=None):
            try:
                start = entry.index(tk.SEL_FIRST)
                end = entry.index(tk.SEL_LAST)
                entry.delete(start, end)
            except tk.TclError:
                pass
            return "break"

        def _select_all(_=None):
            entry.selection_range(0, tk.END)
            return "break"

        def _show_menu(event):
            menu = tk.Menu(entry, tearoff=0)
            menu.add_command(label="Вырезать", command=_cut)
            menu.add_command(label="Копировать", command=_copy)
            menu.add_command(label="Вставить", command=_paste)
            menu.add_separator()
            menu.add_command(label="Удалить", command=_delete)
            menu.add_separator()
            menu.add_command(label="Выделить всё", command=_select_all)
            menu.tk_popup(event.x_root, event.y_root)

        entry.bind("<Button-3>", _show_menu)
        entry.bind("<Control-KeyPress>", lambda e: None)
        entry.bind("<Control-c>", lambda e: _copy())
        entry.bind("<Control-x>", lambda e: _cut())
        entry.bind("<Control-v>", lambda e: _paste())
        entry.bind("<Control-a>", lambda e: _select_all())

    def _get_value(self, key: str) -> str:
        return str(getattr(self._config.smtp, key, ""))

    def _on_enabled_toggle(self) -> None:
        enabled = self._enabled_var.get()
        for entry in self._entries.values():
            if hasattr(entry, 'entry') and isinstance(entry.entry, tk.Entry):
                entry.entry.config(state=tk.NORMAL if enabled else tk.DISABLED)


    def _create_tooltip(self, widget, text):
        tooltip = None

        def on_enter(event):
            nonlocal tooltip
            x = widget.winfo_rootx() - 250
            y = widget.winfo_rooty() + event.y

            tooltip = tk.Toplevel(widget)
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{x}+{y}")
            tooltip.wm_attributes("-topmost", True)
            tooltip.lift()

            label = tk.Label(tooltip, text=text, justify=tk.LEFT,
                            background="#ffffff", relief=tk.SOLID, borderwidth=1,
                            font=("Segoe UI", 9))
            label.pack(padx=5, pady=5)

        def on_leave(event):
            nonlocal tooltip
            if tooltip:
                tooltip.destroy()
                tooltip = None

        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)


    def refresh(self, config: Config) -> None:
        self._config = config
        self._enabled_var.set(bool(config.smtp.enabled))
        for key, var in self._vars.items():
            var.set(self._get_value(key))
        self._on_enabled_toggle()
