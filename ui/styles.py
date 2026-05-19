from tkinter import ttk

ACCENT_PRIMARY = "#4f46e5"
ACCENT_TEXT = "#1e1b4b"


def apply(style: ttk.Style) -> None:
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure("TFrame", background="#ffffff")
    style.configure("TLabel", background="#ffffff", foreground=ACCENT_TEXT)
    style.configure("TCheckbutton", background="#ffffff", foreground=ACCENT_TEXT)

    style.configure(
        "TButton",
        font=("Segoe UI", 10),
        padding=(14, 8),
    )
    style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(18, 10))
    style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=(18, 10))

    progress_colors = dict(
        troughcolor="#dbdddc",
        background=ACCENT_PRIMARY,
        bordercolor="#edf2f0",
        lightcolor=ACCENT_PRIMARY,
        darkcolor=ACCENT_PRIMARY,
    )
    style.configure("Horizontal.TProgressbar", **progress_colors)
    style.configure("Vacancy.Horizontal.TProgressbar", **progress_colors)
    style.configure(
        "TEntry",
        background="#ffffff",
        foreground="#1a2e25",
        bordercolor="#e2e8e6",
        lightcolor="#e2e8e6",
        darkcolor="#e2e8e6",
        fieldbackground="#ffffff",
    )
    style.configure(
        "TLabelframe",
        background="#ffffff",
        foreground="#1a2e25",
        bordercolor="#edf2f0",
        borderwidth=1,
        relief="flat",
    )
    style.configure(
        "TLabelframe.Label",
        background="#ffffff",
        foreground=ACCENT_PRIMARY,
        font=("Segoe UI", 10, "bold"),
    )
    style.configure(
        "Treeview",
        background="#ffffff",
        foreground=ACCENT_TEXT,
        fieldbackground="#ffffff",
        bordercolor="#e2e8e6",
    )
    style.configure(
        "Treeview.Heading",
        background="#f1f5f3",
        foreground=ACCENT_TEXT,
        font=("Segoe UI", 10, "bold"),
    )
    style.configure("TNotebook", background="#ffffff", bordercolor="#e2e8e6")
    style.configure(
        "TNotebook.Tab",
        background="#f8fafb",
        foreground=ACCENT_TEXT,
        padding=[20, 10],
        font=("Segoe UI", 10),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", "#ffffff"), ("active", "#f1f5f3")],
        foreground=[("selected", ACCENT_PRIMARY), ("active", ACCENT_TEXT)],
    )



