# Run .\prereqs.cmd to install these
from tendo import singleton # pip install tendo
import tkinter as tk, tkinter.messagebox # pip install tk
import sys

# Import other files
from controlpanel import ControlPanel

# Verify there is only one instance
try:
    singleton.SingleInstance()
except:
    tkinter.messagebox.showinfo(title="Important information!", message="Open-Screenmate is already running! Use the control panel to spawn a new screenmate.")
    sys.exit()

def main():
    root = tk.Tk()
    ControlPanel(root);
    root.mainloop()

# java
if __name__ == "__main__":
    main()
