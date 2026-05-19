


import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    import customtkinter as ctk
    print("customtkinter imported successfully")


    root = ctk.CTk()
    root.title("Test")
    root.geometry("400x300")


    button = ctk.CTkButton(root, text="Test Button")
    button.pack(pady=20)

    print("Basic CTk test passed")
    root.destroy()

except ImportError as e:
    print(f"Import error: {e}")
except Exception as e:
    print(f"Other error: {e}")

print("Test completed")
