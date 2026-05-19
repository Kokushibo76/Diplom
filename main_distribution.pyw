from tkinterdnd2 import TkinterDnD
from ui.distribution_window import DistributionWindow

if __name__ == "__main__":
    root = TkinterDnD.Tk()
    DistributionWindow(root)
    root.mainloop()
