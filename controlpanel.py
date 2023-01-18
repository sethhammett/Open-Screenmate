DEBUG = True;

# Run .\prereqs.cmd to install these
import tkinter as tk, tkinter.simpledialog, tkinter.messagebox # pip install tk
from ruamel.yaml import YAML # pip install ruamel.yaml
import pystray # pip install pystray
from PIL import Image
import random, sys, os

from screenmate import Screenmate
from about import About

class ControlPanel:
    def __init__(self, root):
        self.root = root

        self.yaml = YAML(typ="rt")
        self.yaml.explicit_start = True

        self.screenmates = []
        self.all_data = {}
        self.icons = {}
        self.cur_mate = ""

        self.load_data()
        self.setup_frame()
        self.select_mate(self.folder_list[0])

        self.root.iconbitmap(default="icon.ico")
        self.root.iconphoto(False, tk.PhotoImage(file="icon.png"))
        self.root.title("Open-Screenmate Control Panel")
        self.root.protocol('WM_DELETE_WINDOW', self.hide_window)
        self.root.lift()
    
    def hide_window(self):
        self.root.iconify()
        image = Image.open("icon.png")
        menu = (
                pystray.MenuItem(text='Show', action=self.show_window, default=True),
                pystray.MenuItem(text='Quit', action=self.quit_window),
               )
        self.icon = pystray.Icon(name="name", icon=image, title="My System Tray Icon", menu=menu)
        self.icon.run_detached()
    
    def show_window(self):
        self.icon.stop()
        self.root.after(0, self.root.deiconify)
    
    def quit_window(self):
        self.icon.stop()
        self.root.after(0, self.root.destroy)

    # Load character config
    def select_mate(self, name):
        self.cur_mate = name

        self.basedir = f"Screenmates/{name}/"
        
        self.lbl_icon.configure(image=self.icons[name])
        self.lbl_cur.configure(text=f"Name: {self.all_data[name]['name']}")
        self.lbl_desc.configure(text=f"Info: {self.all_data[name]['description']}")
    
    # Load settings and all screenmates
    def load_data(self):
        # Load global config
        self.settings = {}

        with open("settings.yml", "r") as f:
            self.settings = self.yaml.load(f.read())
        
        # Load all screenmates
        self.folder_list = os.listdir("Screenmates")

        for item in self.folder_list:
            with open(f"Screenmates/{item}/{item}.yml", "r") as f:
                self.all_data[item] = self.yaml.load(f.read())
            
            self.icons[item] = tk.PhotoImage(file=f"Screenmates/{item}/icon.png", width=32, height=32)
    
    # Save global settings
    def save_data(self):
        with open("settings.yml", "w") as f:
            self.yaml.dump(self.settings, f)
    
    # Setup widgets
    def setup_frame(self):
        menu_bar = tk.Menu(self.root)

        menu_settings = tk.Menu(menu_bar, tearoff=0)
        menu_settings.add_command(label="Title Glue", command=self.menu_glue)

        menu_bar.add_cascade(label="Settings", menu=menu_settings)
        menu_bar.add_command(label="About", command=self.menu_about)

        self.root.configure(menu=menu_bar)

        frm_root = tk.Frame(self.root)
        frm_root.grid_rowconfigure(0, weight=1)
        frm_root.grid_columnconfigure(0, weight=1)

################################################################################

        frm_list = tk.Frame(frm_root)
        frm_list.grid_rowconfigure(0, weight=1)
        frm_list.grid_columnconfigure(0, weight=1)

        self.lbx_mates = tk.Listbox(frm_list, height=10)
        self.lbx_mates.grid(column=0, row=0, sticky=tk.NSEW)
        self.lbx_mates.bind('<<ListboxSelect>>', self.list_click)
        self.lbx_mates.bind('<Double-1>', self.list_double)

        self.add_mates()

        scl_mates = tk.Scrollbar(frm_list)
        scl_mates.grid(column=1, row=0, sticky=tk.NS)

        self.lbx_mates.config(yscrollcommand=scl_mates.set)
        scl_mates.config(command=self.lbx_mates.yview)

################################################################################

        frm_list.grid(column=0, row=0, sticky=tk.NSEW);

################################################################################

        frm_info = tk.Frame(frm_root)
        frm_info.grid_columnconfigure(1, weight=1)

        self.lbl_icon = tk.Label(frm_info, image=None)
        self.lbl_icon.grid(column=0, row=0, rowspan=2, sticky=tk.NSEW, padx=10);

        self.lbl_cur = tk.Label(frm_info, text=f"Loading...", anchor=tk.W)
        self.lbl_cur.grid(column=1, row=0, sticky=tk.EW);

        self.lbl_desc = tk.Label(frm_info, text=f"Loading...", anchor=tk.W)
        self.lbl_desc.grid(column=1, row=1, sticky=tk.EW);

################################################################################

        frm_info.grid(column=0, row=1, sticky=tk.EW);

        frm_buttons = tk.Frame(frm_root)
        frm_buttons.grid_columnconfigure(0, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(1, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(2, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(3, weight=1, uniform="buttons")

        btn_new = tk.Button(frm_buttons, text="Spawn New", command=self.spawn_new)
        btn_new.grid(column=0, row=0, sticky=tk.EW, padx=10)

        btn_delrand = tk.Button(frm_buttons, text="Delete Random", command=self.delete_rand)
        btn_delrand.grid(column=1, row=0, sticky=tk.EW, padx=(0, 10))

        btn_delall = tk.Button(frm_buttons, text="Delete All", command=self.delete_all)
        btn_delall.grid(column=2, row=0, sticky=tk.EW, padx=(0, 10))

        btn_quit = tk.Button(frm_buttons, text="Quit", command=self.quit)
        btn_quit.grid(column=3, row=0, sticky=tk.EW, padx=(0, 10))

        frm_buttons.grid(column=0, row=2, sticky=tk.EW, pady=10);

        frm_root.pack(fill=tk.BOTH, expand=True)
    
    def menu_glue(self):
        if DEBUG: print("Glue prompt opened!")

        input = tkinter.simpledialog.askinteger("Title Glue", "How many pixels can the window be moved\nbefore screenmates fall off? (0-1000)", parent=self.root, minvalue=0, maxvalue=1000)

        if input is not None:
            self.settings["title_glue"] = input
            if DEBUG: print(f"Received {input}!")
        
            self.save_data()
    
    def menu_about(self):
        if DEBUG: print("About dialogue opened!")

        About(tk.Toplevel())
    
    # Add screenmates to list
    def add_mates(self):
        for item in self.all_data:
            self.lbx_mates.insert(tk.END, self.all_data[item]['name'])

    # List item selected callback
    def list_click(self, event):
        selected = self.lbx_mates.curselection()

        self.select_mate(self.folder_list[selected[0]])
    
    # Double-click callback
    def list_double(self, event):
        self.spawn_new()

    # Spawn a new screenmate
    def spawn_new(self):
        if len(self.screenmates) >= 40:
            tkinter.messagebox.showwarning(title="Warning!", message=f"Having more than 40 screenmates can cause instability! (There are {len(self.screenmates)} currently spawned.)")
        
        if DEBUG: print(f"Spawned a new {self.cur_mate}")

        new_mate = Screenmate(tk.Toplevel(), self.settings, self.all_data[self.cur_mate], self.basedir, self)
        self.screenmates.append(new_mate)

    # Delete a random screenmate
    def delete_rand(self):
        if len(self.screenmates) > 0:
            to_delete = random.choice(self.screenmates)
            to_delete.delete_no_cp()
            self.screenmates.remove(to_delete)

            if DEBUG: print("Deleted a random screenmate!")

    # Delete all screenmates
    def delete_all(self):
        if DEBUG: print(f"Deleted {len(self.screenmates)} screenmates!")

        for instance in self.screenmates: instance.delete_no_cp()

        self.screenmates = []

    # Quit the program
    def quit(self): sys.exit()
