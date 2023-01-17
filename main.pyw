DEBUG = True

# Run .\prereqs.cmd to install these
from tendo import singleton # pip install tendo
from ruamel.yaml import YAML # pip install ruamel.yaml
import tkinter as tk, tkinter.messagebox # pip install tk
import win32gui # pip install pywin32
import sys, random

# Verify there is only one instance
try: singleton.SingleInstance()
except:
    tkinter.messagebox.showinfo(title="Important information!", message="Open-Screenmate is already running! Use the control panel to spawn a new screenmate.")
    sys.exit()

# Direction constants
DIR_LEFT, DIR_UP, DIR_RIGHT, DIR_DOWN = range(4)
dir_strings = [ "left", "up", "right", "down" ]

class ControlPanel:
    def __init__(self, root):
        self.root = root

        yaml = YAML(typ="safe")

        # Load global config
        self.global_data = {}
        with open("global.yml", "r") as f:
            self.global_data = yaml.load(f.read())

        self.basedir = f"Screenmates/{self.global_data['mate']}"

        # Load character config
        self.config = {}
        with open(f"{self.basedir}/config.yml", "r") as f:
            self.config = yaml.load(f.read())

        self.screenmates = []

        self.lbl_title = tk.Label(self.root, text="Open-Screenmate Control Panel")
        self.lbl_title.pack()

        self.lbl_cur = tk.Label(self.root, text=f"Current screenmate: {self.global_data['mate']}")
        self.lbl_cur.pack()

        self.btn_new = tk.Button(self.root, text="Spawn New", command=self.spawn_new)
        self.btn_new.pack()

        self.btn_delrand = tk.Button(self.root, text="Delete Random", command=self.delete_rand)
        self.btn_delrand.pack()

        self.btn_delall = tk.Button(self.root, text="Delete All", command=self.delete_all)
        self.btn_delall.pack()

        self.btn_quit = tk.Button(self.root, text="Quit", command=self.quit)
        self.btn_quit.pack()

        self.root.lift()
        self.root.iconbitmap("file.ico")
        self.root.title("Control Panel")

    # Spawn a new screenmate
    def spawn_new(self): self.screenmates.append(Screenmate(tk.Toplevel(), self.global_data, self.config, self.basedir))

    # Delete a random screenmate
    def delete_rand(self):
        if len(self.screenmates) > 0:
            to_delete = random.choice(self.screenmates)
            to_delete.delete()
            self.screenmates.remove(to_delete)

    # Delete all screenmates
    def delete_all(self):
        for instance in self.screenmates: instance.delete()
        self.screenmates = []

    # Quit the program
    def quit(self): sys.exit()

class Screenmate:
    def __init__(self, root, global_data, config, basedir):
        self.root, self.global_data, self.config, self.basedir = root, global_data, config, basedir

        # Put window in random position above screen
        self.window_x = random.randint(0, self.root.winfo_screenwidth() - self.config["width"])
        self.window_y = -self.config["height"] + 10

        # Window offset for sitting on edge
        self.win_ofs_x, self.win_ofs_y = 0, 0

        self.was_grabbed = False
        self.old_hwnd, self.hwnd, self.root_hwnd = 0, 0, 0

        self.frame = 0 # Current frame

        self.animation, self.direction, self.mood = "falling", DIR_DOWN, self.config["moods"][0]
        self.cur_image = ""

        # Reset velocity
        self.x_vel, self.y_vel = 0, 0

        self.create_images()

        # Create transparent image and resize window to fit it
        self.label = tk.Label(self.root, bg=self.config["transparent"], borderwidth=0)
        self.label.pack(fill=tk.BOTH, expand=True)

        # Add mouse binds
        self.label.bind("<ButtonPress-1>", self.start_move)
        self.label.bind("<ButtonRelease-1>", self.stop_move)
        self.label.bind("<B1-Motion>", self.do_move)
        self.label.bind("<Double-Button-3>", self.delete)

        # Window size and bring to front
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.config['width']}x{self.config['height']}")
        self.root.lift()

        # Update thingies
        self.update_pos()
        self.update_sprite()

        # Set some window info or something
        self.root.wm_attributes("-topmost", True)
        self.root.wm_attributes("-transparentcolor", self.config["transparent"])
        self.root.iconphoto(False, tk.PhotoImage(file=f"{basedir}/{self.config['icon']}"))
        self.root.title(self.config["name"])

        # Start loops
        self.tick()
        self.change_action()
        self.change_mood()
    
    # Main loop thingy
    def tick(self):
        self.update_sprite()

        # Apply gravity and collision
        if self.animation == "falling" or self.animation == "jumping":
            # Hit head on top of screen
            if self.animation == "jumping" and self.window_y < 0:
                self.y_vel = 5
                self.x_vel /= 2
            
            # Do some movement stuff
            self.old_window_y = self.window_y
            self.window_x += self.x_vel
            self.window_y += self.y_vel

            # If outside screen then wrap around
            if self.window_x >= self.root.winfo_screenwidth(): self.window_x = -self.config["width"]
            if self.window_x + self.config["width"] < 0: self.window_x = self.root.winfo_screenwidth()

            self.update_pos()
            self.y_vel += self.config["gravity"]

            # Check what window the sprite is touching
            x = round(self.window_x + self.config["width"] / 2 + self.win_ofs_x)
            y = round(self.window_y + self.config["height"] + self.win_ofs_y)
            self.old_hwnd, self.old_root_hwnd = self.hwnd, self.root_hwnd
            self.hwnd = win32gui.WindowFromPoint((x, y))

            # Only get the root window when touching a new window to save cycles
            if self.hwnd != self.old_hwnd:
                if self.hwnd != 0: self.root_hwnd = self.get_root(self.hwnd)
                else: self.root_hwnd = 0
            
            # If was grabbed, match old and new HWNDs
            if self.was_grabbed:
                self.old_hwnd, self.old_root_hwnd = self.hwnd, self.root_hwnd
                self.was_grabbed = False

            if self.window_y + self.config["height"] >= self.root.winfo_screenheight(): # You are on the bottom of the screen.
                self.window_y = self.root.winfo_screenheight() - self.config["height"]
                self.x_vel = 0
                self.update_pos()
                self.set_anim("fallen")
                self.root.after(1000, self.unfall)
            elif self.root_hwnd != 0: # Are you touching a window?
                # If so, is the window a window and visible?
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    self.win_rect = win32gui.GetWindowRect(self.root_hwnd)

                    # Did your feet touch the title bar?
                    if self.old_window_y + self.config["height"] < self.win_rect[1] and self.window_y + self.config["height"] >= self.win_rect[1]:
                        self.window_y = self.win_rect[1] - self.config["height"]
                        self.update_pos()
                        self.set_anim("fallen")
                        self.x_vel = 0
                        self.root.after(1000, self.unfall)
        elif self.animation != "grabbed":
            # Are you touching a window?
            if self.root_hwnd != 0 and self.window_y + self.config["height"] < self.root.winfo_screenheight():
                # If so, is the window a window and visible?
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    rect = win32gui.GetWindowRect(self.root_hwnd)

                    # The window didn't move
                    if rect == self.win_rect:
                        x = round(self.window_x + self.config["width"] / 2 + self.win_ofs_x)
                        y = round(self.window_y + self.config["height"] + self.win_ofs_y)

                        # The window didn't move but you aren't touching it anymore, meaning it is now behind another window.
                        if self.get_root(win32gui.WindowFromPoint((x, y))) != self.hwnd:
                            self.y_vel = 0
                            self.set_anim("falling")
                    elif rect[1] < self.win_rect[1] + self.global_data["title_glue"]: # The window moved
                        self.window_x += rect[0] - self.win_rect[0]
                        self.window_y = rect[1] - self.config["height"]
                        self.update_pos()
                        self.win_rect = rect
                    elif rect[1] > self.win_rect[1]: # The window moved past the glue threshold so you are now falling :D
                        self.y_vel = 0
                        self.set_anim("falling")
                else: # The window has been closed, you are now falling
                    self.y_vel = 0
                    self.set_anim("falling")

        if self.animation == "walking":
            # Walk left
            if self.direction == DIR_LEFT:
                self.window_x -= self.config["walk_speed"]
                self.update_pos()

                # You are near a window edge, reverse!
                if self.window_x + self.config["width"] / 2 < self.win_rect[0]:
                    self.direction = DIR_RIGHT
                    self.update_sprite()
                
                # Wrap around screen
                if self.window_x >= self.root.winfo_screenwidth():
                    self.window_x = -self.config["width"]
                    self.update_pos()
            
            # Walk right
            if self.direction == DIR_RIGHT:
                self.window_x += self.config["walk_speed"]
                self.update_pos()

                # You are near a window edge, reverse!
                if self.window_x + self.config["width"] / 2 > self.win_rect[3]:
                    self.direction = DIR_LEFT
                    self.update_sprite()
                
                # Wrap around screen
                if self.window_x + self.config["width"] < 0:
                    self.window_x = self.root.winfo_screenwidth()
                    self.update_pos()

        self.frame += 1

        self.root.after(16, self.tick) # Repeat 60 times per second

    def change_action(self):
        # If physics are not applied, change animation and direction
        if self.animation != "falling" and self.animation != "grabbed" and self.animation != "fallen" and self.animation != "jumping":
            old_dir = self.direction
            new_anim = random.choice(self.config[self.mood]) # Randomize animation

            if new_anim == "edge" and self.window_y + self.config["height"] >= self.root.winfo_screenheight(): # Can't hang over screen edge!
                new_anim = self.animation
            
            self.direction = random.choice([DIR_LEFT, DIR_LEFT, DIR_RIGHT, DIR_RIGHT, DIR_UP, DIR_DOWN]) # More likely to go left or right than up or down

            if new_anim == "jumping":
                self.direction = random.choice([DIR_LEFT, DIR_RIGHT])
                self.x_vel, self.y_vel = (self.direction - 1) * 10, -10

            # No directions, set to down
            if "nodir" in self.config["sprites"][self.animation]: self.direction = DIR_DOWN

            # Drop down from edge
            if self.animation == "edge" and random.choice([0, 0, 1]) == 1:
                new_anim = "falling"
                self.direction = DIR_DOWN
                self.x_vel, self.y_vel = 0, 0
                self.window_y += 41
                self.set_ofs(0, 0)
            
            if self.direction != old_dir and DEBUG: print(f"Direction changed to {dir_strings[self.direction]}!")
            
            self.set_anim(new_anim)
            self.update_pos()
        
        self.root.after(random.randint(3000, 8000), self.change_action)
    
    def change_mood(self):
        if self.window_x + self.config["width"] < 0 or self.window_x >= self.root.winfo_screenwidth(): self.mood = "outside_screen"
        else: self.mood = random.choice(self.config["moods"])
        
        if DEBUG: print(f"Mood changed to {self.mood}!")
        
        self.root.after(random.randint(20000, 30000), self.change_mood)
    
    # Find the correct image for animation, direction, and frame
    def update_sprite(self):
        dir_str = dir_strings[self.direction]

        # If there are no directions
        if "nodir" in self.config["sprites"][self.animation]: dir_str = "all"
        
        new_image = self.config["sprites"][self.animation]["directions"][dir_str][round(self.frame * 16 / 1000 * self.config["sprites"][self.animation]["fps"]) % self.config["sprites"][self.animation]["frames"]]

        # Only update the image if it changed
        if self.cur_image != new_image:
            self.cur_image = new_image
            self.label.configure(image=self.images[self.cur_image])
            self.label.image = self.images[self.cur_image]
    
    # Wake up!
    def unfall(self):
        if self.animation == "fallen": self.set_anim("idle")
    
    # Load images into dictionary
    def create_images(self):
        self.images = {}

        for key in self.config["sprites"].keys(): # Every animation
            for dir in self.config["sprites"][key]["directions"]: # Every direction
                for i in self.config["sprites"][key]["directions"][dir]: # Every frame
                    if not i in self.images:
                        self.images[i] = tk.PhotoImage(file=f"{self.basedir}/sprites/{i}")

    # Dragging has started
    def start_move(self, event):
        self.offset_x, self.offset_y = event.x, event.y
        self.x_vel, self.y_vel = 0, 0
        self.set_anim("grabbed")

    # Dragging has stopped, you are now falling :D
    def stop_move(self, event):
        self.offset_x, self.offset_y = 0, 0
        if self.direction == 1: self.direction = 3
        self.was_grabbed = True
        self.set_anim("falling")

    # You are being dragged
    def do_move(self, event):
        deltax, deltay = event.x - self.offset_x, event.y - self.offset_y
        self.window_x, self.window_y = self.root.winfo_x() + deltax, self.root.winfo_y() + deltay
        self.update_pos()
    
    # Update the window position
    def update_pos(self):
        self.root.geometry(f"+{round(self.window_x + self.win_ofs_x)}+{round(self.window_y + self.win_ofs_y)}")
    
    # Set the visual offset
    def set_ofs(self, x, y):
        if self.win_ofs_x != x or self.win_ofs_y != y:
            if DEBUG: print("Offset updated!")
            self.win_ofs_x, self.win_ofs_y = x, y
            self.update_pos()
    
    # Set the animation
    def set_anim(self, new_anim):
        if new_anim != self.animation:
            if new_anim == "edge": self.set_ofs(0, 41)
            else: self.set_ofs(0, 0)

            self.animation = new_anim
            if DEBUG: print(f"Animation changed to {new_anim}!")
            self.update_sprite()

    # Delete this screenmate
    def delete(self): self.root.destroy()
    
    # Get window root
    def get_root(self, hwnd):
        while win32gui.GetParent(hwnd) != 0: hwnd = win32gui.GetParent(hwnd)
        return hwnd

def main():
    root = tk.Tk()
    ControlPanel(root);
    root.mainloop()

if __name__ == "__main__":
    main()
