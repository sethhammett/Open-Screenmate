import tkinter as tk # pip install tk
import win32gui # pip install pywin32
from ruamel.yaml import YAML # pip install ruamel.yaml
import random

DIR_LEFT = 0;
DIR_UP = 1;
DIR_RIGHT = 2;
DIR_DOWN = 3;

dirs = [
    "left",
    "up",
    "right",
    "down",
];

yaml = YAML(typ="safe");
global_data = {};

with open("global.yml", "r") as f:
    global_data = yaml.load(f.read());

basedir = f"Screenmates/{global_data['mate']}";
spritedir = f"{basedir}/sprites";

config = {};

with open(f"{basedir}/config.yml", "r") as f:
    config = yaml.load(f.read());

def get_root(hwnd):
    while win32gui.GetParent(hwnd) != 0:
        hwnd = win32gui.GetParent(hwnd);
    
    return hwnd;

class App():
    def __init__(self):
        self.root = tk.Tk();

        self.window_x = 0;
        self.window_y = 0;

        self.was_grabbed = False;

        self.old_hwnd = 0;
        self.hwnd = 0;
        self.root_hwnd = 0;

        self.tick = 0;

        self.animation = "falling";
        self.direction = 3;

        self.x_vel = 0;
        self.y_vel = 0;

        self.create_images();

        self.label = tk.Label(self.root, bg=config['transparent'], borderwidth=0);
        self.root.overrideredirect(True);
        self.root.geometry(f"{config['width']}x{config['height']}");
        self.update_pos();
        self.update_sprite();
        self.root.lift();
        self.root.wm_attributes("-topmost", True);
        self.root.wm_attributes("-transparentcolor", config['transparent']);
        self.root.iconphoto(False, tk.PhotoImage(file=f"{basedir}/{config['icon']}"));
        self.root.title(config['name']);
        self.label.bind("<ButtonPress-1>", self.start_move);
        self.label.bind("<ButtonRelease-1>", self.stop_move);
        self.label.bind("<B1-Motion>", self.do_move);
        self.label.bind("<Double-Button-1>", self.quit);
        self.label.pack(fill=tk.BOTH, expand=True);
        self.frame();
        self.root.mainloop();
    
    def frame(self):
        if self.animation == "jumping":
            self.y_vel = -10;
            self.x_vel = (self.direction - 1) * 10;
            self.update_sprite();
        
        if self.animation == "falling" or self.animation == "jumping":
            self.old_window_y = self.window_y;
            self.window_x += self.x_vel;
            self.window_y += self.y_vel;
            self.update_pos();
            self.y_vel += config['gravity'];

            x = round(self.window_x + config['width'] / 2);
            y = round(self.window_y + config['height']);
            self.old_hwnd = self.hwnd;
            self.old_root_hwnd = self.root_hwnd;
            self.hwnd = win32gui.WindowFromPoint((x, y));

            if self.hwnd != self.old_hwnd:
                if self.hwnd != 0:
                    self.root_hwnd = get_root(self.hwnd);
                else:
                    self.root_hwnd = 0;
            
            if self.was_grabbed:
                self.old_hwnd = self.hwnd;
                self.old_root_hwnd = self.root_hwnd;
                self.was_grabbed = False;

            if self.root_hwnd != 0:
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    self.win_rect = win32gui.GetWindowRect(self.root_hwnd);

                    if self.old_window_y + config['height'] < self.win_rect[1] and self.window_y + config['height'] >= self.win_rect[1]:
                        self.window_y = self.win_rect[1] - config['height'];
                        self.update_pos();
                        self.animation = "fallen";
                        self.update_sprite();
                        self.x_vel = 0;
                        self.root.after(1000, self.unfall);
            else:
                self.window_y = self.root.winfo_screenheight() - config['height'];
                self.update_pos();
                self.animation = "fallen";
                self.update_sprite();
                self.x_vel = 0;
                self.root.after(1000, self.unfall);
        elif self.animation != "grabbed":
            if self.root_hwnd != 0:
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    rect = win32gui.GetWindowRect(self.root_hwnd);

                    if rect == self.win_rect:
                        x = round(self.window_x + config['width'] / 2);
                        y = round(self.window_y + config['height']);
                        if win32gui.WindowFromPoint((x, y)) != self.hwnd:
                            self.y_vel = 0;
                            self.animation = "falling";
                            self.update_sprite();
                    
                    if rect[1] < self.win_rect[1] + global_data['title_glue']:
                        self.window_x += rect[0] - self.win_rect[0];
                        self.window_y = rect[1] - config['height'];
                        self.update_pos();
                        self.win_rect = rect;
                    elif rect[1] > self.win_rect[1]:
                        self.y_vel = 0;
                        self.animation = "falling";
                        self.update_sprite();
                else:
                    self.y_vel = 0;
                    self.animation = "falling";
                    self.update_sprite();

        if self.animation == "walking":
            self.update_sprite();

            if self.direction == DIR_LEFT:
                self.window_x -= config['walk_speed'];
                self.update_pos();

                if self.window_x + config['width'] / 2 < self.win_rect[0]:
                    self.y_vel = 0;
                    self.animation = "falling";
                    self.update_sprite();

            if self.direction == DIR_RIGHT:
                self.window_x += config['walk_speed'];
                self.update_pos();

                if self.window_x + config['width'] / 2 > self.win_rect[3]:
                    self.y_vel = 0;
                    self.animation = "falling";
                    self.update_sprite();
        
        if self.animation != "falling" and self.animation != "grabbed" and self.animation != "fallen" and self.animation != "jumping":
            if (self.tick % 50) == 0:
                self.direction = random.choice([0, 0, 1, 2, 2, 3]);
                self.direction = self.direction % 4;

                self.update_sprite();
            
                self.animation = random.choice(config['animations']);

                while self.animation == "jumping" and (self.direction == DIR_UP or self.direction == DIR_DOWN):
                    self.animation = random.choice(config['animations']);

                self.update_sprite();

        self.tick += 1;

        self.root.after(16, self.frame);
    
    def update_sprite(self):
        self.set_image(config['sprites'][self.animation]['directions'][dirs[self.direction]][round(self.tick * 16 / 1000 * config['sprites'][self.animation]['fps']) % config['sprites'][self.animation]['frames']]);
    
    def unfall(self):
        if self.animation == "fallen":
            self.animation = "idle";
            self.update_sprite();
    
    def create_images(self):
        self.images = {};

        for key in config['sprites'].keys():
            for dir in config['sprites'][key]['directions']:
                for i in config['sprites'][key]['directions'][dir]:
                    self.images[i] = tk.PhotoImage(file=f"{spritedir}/{i}");

    def set_image(self, id):
        self.label.configure(image=self.images[id]);
        self.label.image = self.images[id];

    def start_move(self, event):
        self.offset_x = event.x;
        self.offset_y = event.y;
        self.x_vel = 0;
        self.y_vel = 0;
        self.animation = "grabbed";
        self.update_sprite();

    def stop_move(self, event):
        self.offset_x = None;
        self.offset_y = None;
        if self.direction == 1:
            self.direction = 3;
        self.was_grabbed = True;
        self.animation = "falling";
        self.update_sprite();

    def do_move(self, event):
        deltax = event.x - self.offset_x;
        deltay = event.y - self.offset_y;
        self.window_x = self.root.winfo_x() + deltax;
        self.window_y = self.root.winfo_y() + deltay;
        self.update_pos();
    
    def update_pos(self):
        self.root.geometry(f"+{round(self.window_x)}+{round(self.window_y)}");

    def quit(self):
        self.root.destroy();

if __name__ == "__main__":
    app = App();
