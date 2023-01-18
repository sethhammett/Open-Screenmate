YEAR: str    = "2023"
VERSION: str = f"v2023.1.18"

# Run .\prereqs.cmd to install these
import tkinter as tk # pip install tk

class About:
    def __init__(self, root):
        self.root: tk.Toplevel = root

        self.setup_frame()

        self.root.resizable(False, False)
        self.root.iconphoto(False, tk.PhotoImage(file="icon.png"))
        self.root.title("About Open-Screenmate")
        self.root.lift()
        self.root.grab_set()
        self.root.focus_set()
    
    def setup_frame(self):
        frm_root: tk.Frame = tk.Frame(self.root)

        icon: tk.PhotoImage = tk.PhotoImage(file="icon.png", width=64, height=64)

        lbl_icon: tk.Label = tk.Label(frm_root, image=icon)
        lbl_icon.image: tk.PhotoImage = icon
        lbl_icon.grid(column=0, row=0, rowspan=3, padx=(0, 10), sticky=tk.NSEW);

        lbl_name: tk.Label = tk.Label (frm_root, text=f"Open-Screenmate {VERSION}", anchor=tk.W)
        lbl_info: tk.Label = tk.Label (frm_root, text=f"©MoreFoxBeans {YEAR}", anchor=tk.W)
        btn_back: tk.Label = tk.Button(frm_root, text="Back", command=self.root.destroy, width=8)

        lbl_name.grid(column=1, row=0, sticky=tk.NSEW)
        lbl_info.grid(column=1, row=1, sticky=tk.NSEW)
        btn_back.grid(column=1, row=2, sticky=tk.E)

        frm_root.pack(padx=10, pady=10)
