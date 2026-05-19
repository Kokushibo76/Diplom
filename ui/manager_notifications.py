import tkinter as tk
from datetime import datetime
import customtkinter as ctk


class NotificationManager:
    

    def __init__(self, root: tk.Tk, db_client, user_id: int):
        self.root = root
        self.db_client = db_client
        self.user_id = user_id
        self.unread_count = 0
        self.notification_badge = None

    def update_notification_count(self) -> None:
        
        try:

            if not self.root.winfo_exists():
                return
            self.unread_count = self.db_client.get_unread_count(self.user_id)
            print(f"[DEBUG] update_notification_count: user_id={self.user_id}, unread={self.unread_count}")
            if self.unread_count > 0:
                badge_text = "99+" if self.unread_count > 99 else str(self.unread_count)
                if self.notification_badge and self.notification_badge.winfo_exists():
                    self.notification_badge.configure(text=badge_text)
                    self.notification_badge.place(relx=1.0, rely=0.0, x=3, y=-4, anchor="ne")
                    self.notification_badge.lift()
            else:
                if self.notification_badge and self.notification_badge.winfo_exists():
                    self.notification_badge.place_forget()
        except Exception as e:
            print(f"Error updating notification count: {e}")

    def show_notifications(self) -> None:
        
        try:
            notifications = self.db_client.get_notifications(self.user_id)
            print(f"[DEBUG] show_notifications: user_id={self.user_id}, count={len(notifications)}")

            dialog = ctk.CTkToplevel(self.root)
            dialog.title("Уведомления")
            dialog.geometry("500x400")
            dialog.resizable(True, True)
            dialog.configure(fg_color="#ffffff")
            dialog.transient()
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
                        content_row,
                        text="✕",
                        width=28,
                        height=28,
                        font=ctk.CTkFont(size=14, weight="bold"),
                        corner_radius=6,
                        fg_color="#ef4444",
                        hover_color="#dc2626",
                        text_color="#ffffff",
                        border_width=0,
                    )
                    delete_btn.pack(side="right", padx=(8, 0))


                    created_str = ""
                    if notif.get('created_at'):
                        try:
                            dt = datetime.fromisoformat(str(notif['created_at']).replace('T', ' '))
                            created_str = dt.strftime("%d.%m.%Y %H:%M")
                        except:
                            created_str = str(notif['created_at'])

                    time_label = ctk.CTkLabel(
                        notif_frame, text=created_str,
                        font=ctk.CTkFont(size=10), text_color="#9ca3af"
                    )
                    time_label.pack(anchor="w", padx=12, pady=(0, 10))


                    def on_click(event, n_id=notif['id'], is_read=notif['is_read'], frame=notif_frame):
                        if not is_read:
                            self.db_client.mark_notification_read(n_id)
                            self.update_notification_count()

                            frame.configure(fg_color="#ffffff")


                    def on_delete(n_id=notif['id'], frame=notif_frame):
                        if self.db_client.delete_notification(n_id):
                            self.update_notification_count()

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


            self.update_notification_count()

        except Exception as e:
            print(f"Error showing notifications: {e}")

    def set_notification_badge(self, badge_widget):
        """Set the notification badge widget reference."""
        self.notification_badge = badge_widget
