import tkinter as tk # pip install tk
import win32gui # pip install pywin32
import random

DIR_LEFT = 0;
DIR_UP = 1;
DIR_RIGHT = 2;
DIR_DOWN = 3;

IMG_WIDTH = 196;
IMG_HEIGHT = 151;

GRAVITY = .5;
TITLE_GLUE = 20;

WALK_SPEED = 2;
ANIM_SPEED = .2;

animations = [
    "idle",
    "walking",
    "walking",
    "jumping",
    "jumping",
]

images = [
    "Grabbed",
    "Idle0",
    "Idle1",
    "Idle2",
    "Idle3",
    "Falling0",
    "Falling1",
    "Falling2",
    "Falling3",
    "Fallen0",
    "Fallen1",
    "Fallen2",
    "Fallen3",
    "Walk0/0",
    "Walk0/1",
    "Walk0/2",
    "Walk0/3",
    "Walk1/0",
    "Walk1/1",
    "Walk1/2",
    "Walk1/3",
    "Walk2/0",
    "Walk2/1",
    "Walk2/2",
    "Walk2/3",
    "Walk3/0",
    "Walk3/1",
    "Walk3/2",
    "Walk3/3",
];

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

        self.label = tk.Label(self.root, bg="#ff00ff", borderwidth=0);
        self.root.overrideredirect(True);
        self.root.geometry(f"{IMG_WIDTH}x{IMG_HEIGHT}");
        self.update_pos();
        self.update_sprite();
        self.root.lift();
        self.root.wm_attributes("-topmost", True);
        self.root.wm_attributes("-transparentcolor", "#ff00ff");
        self.root.iconphoto(False, tk.PhotoImage(file="icon.png"));
        self.label.bind("<ButtonPress-1>", self.start_move);
        self.label.bind("<ButtonRelease-1>", self.stop_move);
        self.label.bind("<B1-Motion>", self.do_move);
        self.label.bind("<Double-Button-1>", self.quit);
        self.label.pack(fill=tk.BOTH, expand=True);
        self.frame();
        self.root.mainloop();
    
    def frame(self):
        if self.animation == "falling":
            self.old_window_y = self.window_y;
            self.window_x += self.x_vel;
            self.window_y += self.y_vel;
            self.update_pos();
            self.y_vel += GRAVITY;

            x = round(self.window_x + IMG_WIDTH / 2);
            y = round(self.window_y + IMG_HEIGHT);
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

                    if self.old_window_y + IMG_HEIGHT < self.win_rect[1] and self.window_y + IMG_HEIGHT >= self.win_rect[1]:
                        self.window_y = self.win_rect[1] - IMG_HEIGHT;
                        self.update_pos();
                        self.animation = "fallen";
                        self.update_sprite();
                        self.x_vel = 0;
                        self.root.after(1000, self.unfall);
            else:
                self.window_y = self.root.winfo_screenheight() - IMG_HEIGHT;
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
                        x = round(self.window_x + IMG_WIDTH / 2);
                        y = round(self.window_y + IMG_HEIGHT);
                        if win32gui.WindowFromPoint((x, y)) != self.hwnd:
                            self.y_vel = 0;
                            self.animation = "falling";
                            self.update_sprite();
                    
                    if rect[1] < self.win_rect[1] + TITLE_GLUE:
                        self.window_x += rect[0] - self.win_rect[0];
                        self.window_y = rect[1] - IMG_HEIGHT;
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
                self.window_x -= WALK_SPEED;
                self.update_pos();

                if self.window_x + IMG_WIDTH / 2 < self.win_rect[0]:
                    self.y_vel = 0;
                    self.animation = "falling";
                    self.update_sprite();

            if self.direction == DIR_RIGHT:
                self.window_x += WALK_SPEED;
                self.update_pos();

                if self.window_x + IMG_WIDTH / 2 > self.win_rect[3]:
                    self.y_vel = 0;
                    self.animation = "falling";
                    self.update_sprite();
        
        if self.animation == "jumping":
            self.y_vel = -10;
            self.x_vel = (self.direction - 1) * 10;
            self.animation = "falling";
            self.update_sprite();
        
        if self.animation != "falling" and self.animation != "grabbed" and self.animation != "fallen":
            if (self.tick % 50) == 0:
                self.direction = random.choice([0, 0, 1, 2, 2, 3]);
                self.direction = self.direction % 4;

                self.update_sprite();
            
                old_anim = self.animation;
                self.animation = random.choice(animations);

                if self.animation == "jumping" and (self.direction == DIR_UP or self.direction == DIR_DOWN):
                    self.animation = old_anim;

                self.update_sprite();

        self.tick += 1;

        self.root.after(16, self.frame);
    
    def update_sprite(self):
        if self.animation == "grabbed":
            self.set_image("Grabbed");
        
        if self.animation == "falling":
            self.set_image(f"Falling{self.direction}");
        
        if self.animation == "idle":
            self.set_image(f"Idle{self.direction}");

        if self.animation == "walking":
            self.set_image(f"Walk{self.direction}/{round(self.tick * ANIM_SPEED) % 4}");
        
        if self.animation == "jumping":
            self.set_image(f"Falling{self.direction}");
        
        if self.animation == "fallen":
            self.set_image(f"Fallen{self.direction}");
    
    def unfall(self):
        if self.animation == "fallen":
            self.animation = "idle";
            self.update_sprite();
    
    def create_images(self):
        self.images = {};

        for image in images:
            self.images[image] = tk.PhotoImage(file=f"sprites/{image}.gif");
    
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
