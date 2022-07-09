# Run .\prereqs.cmd to install these
import tkinter as tk # pip install tk
import win32gui # pip install pywin32
import win32api
import win32con
from ruamel.yaml import YAML # pip install ruamel.yaml
import random

# Direction constants
DIR_LEFT = 0;
DIR_UP = 1;
DIR_RIGHT = 2;
DIR_DOWN = 3;

# Map directions to strings
dirs = [
    "left",
    "up",
    "right",
    "down",
];

# Load global config
yaml = YAML(typ="safe");
global_data = {};

with open("global.yml", "r") as f:
    global_data = yaml.load(f.read());

basedir = f"Screenmates/{global_data['mate']}";
spritedir = f"{basedir}/sprites";

# Load character config
config = {};

with open(f"{basedir}/config.yml", "r") as f:
    config = yaml.load(f.read());

# Get window root
def get_root(hwnd):
    while win32gui.GetParent(hwnd) != 0:
        hwnd = win32gui.GetParent(hwnd);
    
    return hwnd;

class App():
    def __init__(self):
        self.root = tk.Tk();

        # Put window in random position above screen
        self.window_x = random.randint(0, self.root.winfo_screenwidth() - config['width']);
        self.window_y = -config['height'];

        self.win_ofs_x = 0;
        self.win_ofs_y = 0;

        self.was_grabbed = False;

        self.old_hwnd = 0;
        self.hwnd = 0;
        self.root_hwnd = 0;

        self.tick = 0;

        self.animation = "falling";
        self.direction = DIR_DOWN;
        self.mood = config['moods'][0];

        self.cur_image = "";

        # Reset velocity
        self.x_vel = 0;
        self.y_vel = 0;

        self.create_images();

        # Create transparent image and resize window to fit it
        self.label = tk.Label(self.root, bg=config['transparent'], borderwidth=0);
        self.root.overrideredirect(True);
        self.root.geometry(f"{config['width']}x{config['height']}");

        # Update thingies
        self.update_pos();
        self.update_sprite();

        # Idk what this does
        self.root.lift();

        # Set some window info
        self.root.wm_attributes("-topmost", True);
        self.root.wm_attributes("-transparentcolor", config['transparent']);
        self.root.iconphoto(False, tk.PhotoImage(file=f"{basedir}/{config['icon']}"));
        self.root.title(config['name']);

        # Add mouse binds
        self.label.bind("<ButtonPress-1>", self.start_move);
        self.label.bind("<ButtonRelease-1>", self.stop_move);
        self.label.bind("<B1-Motion>", self.do_move);
        self.label.bind("<Double-Button-3>", self.close);

        # More stuff
        self.label.pack(fill=tk.BOTH, expand=True);
        self.frame();
        self.change_action();
        self.change_mood();

        self.root.mainloop();
    
    def frame(self): # Main loop thingy
        self.update_sprite();

        if self.animation == "edge":
            self.set_ofs(0, 41);
        else:
            self.set_ofs(0, 0);

        if self.animation == "falling" or self.animation == "jumping": # Apply gravity and collision
            if self.animation == "jumping" and self.window_y < 0: # Hit head on top of screen
                self.y_vel = 5;
                self.x_vel /= 2;
            
            # Do some movement stuff
            self.old_window_y = self.window_y;
            self.window_x += self.x_vel;
            self.window_y += self.y_vel;

            # If outside screen then wrap around
            if self.window_x >= self.root.winfo_screenwidth():
                self.window_x = -config['width'];

            if self.window_x + config['width'] < 0:
                self.window_x = self.root.winfo_screenwidth();

            self.update_pos();
            self.y_vel += config['gravity'];

            # Check what window the sprite is touching
            x = round(self.window_x + config['width'] / 2 + self.win_ofs_x);
            y = round(self.window_y + config['height'] + self.win_ofs_y);
            self.old_hwnd = self.hwnd;
            self.old_root_hwnd = self.root_hwnd;
            self.hwnd = win32gui.WindowFromPoint((x, y));

            # Only get the root window when touching a new window to save cycles
            if self.hwnd != self.old_hwnd:
                if self.hwnd != 0:
                    self.root_hwnd = get_root(self.hwnd);
                else:
                    self.root_hwnd = 0;
            
            # If was grabbed, match old and new HWNDs
            if self.was_grabbed:
                self.old_hwnd = self.hwnd;
                self.old_root_hwnd = self.root_hwnd;
                self.was_grabbed = False;

            if self.window_y + config['height'] >= self.root.winfo_screenheight(): # You are on the bottom of the screen.
                self.window_y = self.root.winfo_screenheight() - config['height'];
                self.x_vel = 0;
                self.update_pos();
                self.animation = "fallen";
                self.update_sprite();
                print(f"Animation changed to {self.animation}!");
                self.root.after(1000, self.unfall);
            elif self.root_hwnd != 0: # Are you touching a window?
                # If so, is the window a window and visible?
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    self.win_rect = win32gui.GetWindowRect(self.root_hwnd);

                    # Did your feet touch the title bar?
                    if self.old_window_y + config['height'] < self.win_rect[1] and self.window_y + config['height'] >= self.win_rect[1]:
                        self.window_y = self.win_rect[1] - config['height'];
                        self.update_pos();
                        self.animation = "fallen";
                        print(f"Animation changed to {self.animation}!");
                        self.update_sprite();
                        self.x_vel = 0;
                        self.root.after(1000, self.unfall);
        elif self.animation != "grabbed":
            if self.root_hwnd != 0 and self.window_y + config['height'] < self.root.winfo_screenheight(): # Are you touching a window?
                # If so, is the window a window and visible?
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    rect = win32gui.GetWindowRect(self.root_hwnd);

                    if rect == self.win_rect: # The window didn't move
                        x = round(self.window_x + config['width'] / 2 + self.win_ofs_x);
                        y = round(self.window_y + config['height'] + self.win_ofs_y);

                        # The window didn't move but you aren't touching it anymore, meaning it is now behind another window.
                        if get_root(win32gui.WindowFromPoint((x, y))) != self.hwnd:
                            self.y_vel = 0;
                            self.animation = "falling";
                            print(f"Animation changed to {self.animation}!");
                            self.update_sprite();
                    elif rect[1] < self.win_rect[1] + global_data['title_glue']: # The window moved
                        self.window_x += rect[0] - self.win_rect[0];
                        self.window_y = rect[1] - config['height'];
                        self.update_pos();
                        self.win_rect = rect;
                    elif rect[1] > self.win_rect[1]: # The window moved past the glue threshold so you are now falling :D
                        self.y_vel = 0;
                        self.animation = "falling";
                        print(f"Animation changed to {self.animation}!");
                        self.update_sprite();
                else: # The window has been closed, you are now falling
                    self.y_vel = 0;
                    self.animation = "falling";
                    print(f"Animation changed to {self.animation}!");
                    self.update_sprite();

        if self.animation == "walking":
            if self.direction == DIR_LEFT: # Walk left
                self.window_x -= config['walk_speed'];
                self.update_pos();

                # You are near a window edge, reverse!
                if self.window_x + config['width'] / 2 < self.win_rect[0]:
                    self.direction = DIR_RIGHT;
                    self.update_sprite();
                
                # Wrap around screen
                if self.window_x >= self.root.winfo_screenwidth():
                    self.window_x = -config['width'];
                    self.update_pos();
            if self.direction == DIR_RIGHT: # Walk right
                self.window_x += config['walk_speed'];
                self.update_pos();

                # You are near a window edge, reverse!
                if self.window_x + config['width'] / 2 > self.win_rect[3]:
                    self.direction = DIR_LEFT;
                    self.update_sprite();
                
                # Wrap around screen
                if self.window_x + config['width'] < 0:
                    self.window_x = self.root.winfo_screenwidth();
                    self.update_pos();

        self.tick += 1;

        self.root.after(16, self.frame); # Repeat 60 times per second

    def change_action(self):
        # If physics are not applied, change animation and direction
        if self.animation != "falling" and self.animation != "grabbed" and self.animation != "fallen" and self.animation != "jumping":
            old_anim = self.animation;
            old_dir = self.direction;

            if self.animation == "edge" and random.choice([0, 1]) == 0: # Drop down from edge
                self.animation = "falling";
                self.direction = DIR_DOWN;
                self.x_vel = 0;
                self.y_vel = 0;
                self.window_y += 41;
                self.set_ofs(0, 0);
            else:
                old_anim = self.animation;
                self.animation = random.choice(config[self.mood]); # Randomize animation

                if self.animation == "edge" and self.window_y + config['height'] >= self.root.winfo_screenheight(): # Can't hang over screen edge!
                    self.animation = old_anim;
                
                self.direction = random.choice([DIR_LEFT, DIR_LEFT, DIR_RIGHT, DIR_RIGHT, DIR_UP, DIR_DOWN]); # More likely to go left or right than up or down

                if self.animation == "jumping":
                    self.direction = random.choice([DIR_LEFT, DIR_RIGHT]); # Only go left or right
                    self.y_vel = -10;
                    self.x_vel = (self.direction - 1) * 10;

                if "nodir" in config["sprites"][self.animation]: # No directions, set to down
                    self.direction = DIR_DOWN;
            
            if self.animation != old_anim:
                print(f"Animation changed to {self.animation}!");
            
            if self.direction != old_dir:
                print(f"Direction changed to {dirs[self.direction]}!");

            self.update_sprite();
            self.update_pos();
        
        self.root.after(random.randint(3000, 8000), self.change_action);
    
    def change_mood(self):
        if self.window_x + config['width'] < 0 or self.window_x >= self.root.winfo_screenwidth():
            self.mood = "outside_screen";
        else:
            self.mood = random.choice(config['moods']);
        
        print(f"Mood changed to {self.mood}!");
        
        self.root.after(random.randint(20000, 30000), self.change_mood);
    
    def update_sprite(self): # Find the correct image for animation, direction, and frame
        dir_str = dirs[self.direction];

        if "nodir" in config["sprites"][self.animation]: # If there are no directions
            dir_str = "all";
        
        new_image = config["sprites"][self.animation]["directions"][dir_str][round(self.tick * 16 / 1000 * config["sprites"][self.animation]["fps"]) % config["sprites"][self.animation]["frames"]];

        if self.cur_image != new_image: # Only update the image if it changed
            self.cur_image = new_image
            self.label.configure(image=self.images[self.cur_image]);
            self.label.image = self.images[self.cur_image];
    
    def unfall(self): # Wake up!
        if self.animation == "fallen":
            self.animation = "idle";
            print(f"Animation changed to {self.animation}!");
            self.update_sprite();
    
    def create_images(self): # Load images into dictionary
        self.images = {};

        for key in config['sprites'].keys(): # Every animation
            for dir in config['sprites'][key]['directions']: # Every direction
                for i in config['sprites'][key]['directions'][dir]: # Every frame
                    if not i in self.images:
                        self.images[i] = tk.PhotoImage(file=f"{spritedir}/{i}");

    def start_move(self, event): # Dragging has started
        self.offset_x = event.x;
        self.offset_y = event.y;
        self.x_vel = 0;
        self.y_vel = 0;
        self.animation = "grabbed";
        print(f"Animation changed to {self.animation}!");
        self.update_sprite();

    def stop_move(self, event): # Dragging has stopped, you are now falling :D
        self.offset_x = None;
        self.offset_y = None;
        if self.direction == 1:
            self.direction = 3;
        self.was_grabbed = True;
        self.animation = "falling";
        print(f"Animation changed to {self.animation}!");
        self.update_sprite();

    def do_move(self, event): # You are being dragged
        deltax = event.x - self.offset_x;
        deltay = event.y - self.offset_y;
        self.window_x = self.root.winfo_x() + deltax;
        self.window_y = self.root.winfo_y() + deltay;
        self.update_pos();
    
    def update_pos(self):
        self.root.geometry(f"+{round(self.window_x + self.win_ofs_x)}+{round(self.window_y + self.win_ofs_y)}");
    
    def set_ofs(self, x, y):
        if self.win_ofs_x != x or self.win_ofs_y != y:
            print("Offset updated!");
            self.win_ofs_x = x;
            self.win_ofs_y = y;
            self.update_pos();

    def close(self, event):
        self.root.destroy();

if __name__ == "__main__":
    app = App();
