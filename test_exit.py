
"""
Тестовый скрипт для проверки корректного завершения приложения
"""
import sys
import tkinter as tk
from tkinterdnd2 import TkinterDnD

def test_exit():
    """Тестируем корректное завершение приложения"""
    root = TkinterDnD.Tk()
    root.title("Тест выхода")
    root.geometry("300x200")

    def on_closing():
        print("Закрытие приложения...")
        try:
            root.quit()
            root.destroy()
            print("Окна закрыты")
        except Exception as e:
            print(f"Ошибка при закрытии: {e}")
            sys.exit(0)
        finally:
            print("Завершение работы")
            sys.exit(0)

    root.protocol("WM_DELETE_WINDOW", on_closing)

    tk.Label(root, text="Тест корректного выхода\nЗакройте окно для проверки").pack(pady=20)
    tk.Button(root, text="Выход", command=on_closing).pack(pady=10)

    print("Запуск теста...")
    root.mainloop()
    print("После mainloop")

if __name__ == "__main__":
    test_exit()
