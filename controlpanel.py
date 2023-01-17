DEBUG = True;

# Run .\prereqs.cmd to install these
import tkinter as tk # pip install tk
from ruamel.yaml import YAML # pip install ruamel.yaml
import random, sys, os

from screenmate import Screenmate

class ControlPanel:
    def __init__(self, root):
        self.root = root

        self.yaml = YAML(typ="safe")

        self.screenmates = []
        self.all_data = {}
        self.cur_mate = ""

        self.load_data()
        self.setup_frame()
        self.select_mate(self.settings['mate'])

        self.root.lift()
        self.root.iconphoto(False, tk.PhotoImage(file="icon.png"))
        self.root.title("Control Panel")

    # Load character config
    def select_mate(self, name):
        self.cur_mate = name

        self.basedir = f"Screenmates/{name}/"
        
        self.lbl_cur.configure(text=f"Current screenmate: {self.all_data[name]['name']}")
        self.lbl_desc.configure(text=f"Description: {self.all_data[name]['description']}")
    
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
    
    # Setup widgets
    def setup_frame(self):
        frm_root = tk.Frame(self.root)

        frm_list = tk.Frame(frm_root)
        frm_list.grid_columnconfigure(0, weight=1)

        self.lbx_mates = tk.Listbox(frm_list, height=10)
        self.lbx_mates.grid(column=0, row=0, sticky="nesw")
        self.lbx_mates.bind('<<ListboxSelect>>', self.list_click)
        self.lbx_mates.bind('<Double-1>', self.list_double)

        self.add_mates()

        scl_mates = tk.Scrollbar(frm_list)
        scl_mates.grid(column=1, row=0, sticky="nesw")

        self.lbx_mates.config(yscrollcommand=scl_mates.set)
        scl_mates.config(command=self.lbx_mates.yview)

        frm_list.pack(fill=tk.X);

        self.lbl_cur = tk.Label(frm_root, text=f"Current screenmate: Loading...")
        self.lbl_cur.pack()

        self.lbl_desc = tk.Label(frm_root, text=f"Description: Loading...")
        self.lbl_desc.pack()

        frm_buttons = tk.Frame(frm_root)
        frm_buttons.grid_columnconfigure(0, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(1, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(2, weight=1, uniform="buttons")
        frm_buttons.grid_columnconfigure(3, weight=1, uniform="buttons")

        btn_new = tk.Button(frm_buttons, text="Spawn New", command=self.spawn_new)
        btn_new.grid(column=0, row=0, sticky="nesw", padx=10)

        btn_delrand = tk.Button(frm_buttons, text="Delete Random", command=self.delete_rand)
        btn_delrand.grid(column=1, row=0, sticky="nesw", padx=(0, 10))

        btn_delall = tk.Button(frm_buttons, text="Delete All", command=self.delete_all)
        btn_delall.grid(column=2, row=0, sticky="nesw", padx=(0, 10))

        btn_quit = tk.Button(frm_buttons, text="Quit", command=self.quit)
        btn_quit.grid(column=3, row=0, sticky="nesw", padx=(0, 10))

        frm_buttons.pack(pady=10, fill=tk.X)

        frm_root.pack()
    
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
        if DEBUG: print(f"Spawned a new {self.cur_mate}")
        self.screenmates.append(Screenmate(tk.Toplevel(), self.settings, self.all_data[self.cur_mate], self.basedir))

    # Delete a random screenmate
    def delete_rand(self):
        if len(self.screenmates) > 0:
            to_delete = random.choice(self.screenmates)
            to_delete.delete()
            self.screenmates.remove(to_delete)

        if DEBUG: print("Deleted a random screenmate!")

    # Delete all screenmates
    def delete_all(self):
        if DEBUG: print(f"Deleted {len(self.screenmates)} screenmates!")

        for instance in self.screenmates: instance.delete()
        self.screenmates = []

    # Quit the program
    def quit(self): sys.exit()
