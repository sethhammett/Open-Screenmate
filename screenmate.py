DEBUG: bool = False

# Run .\prereqs.cmd to install these
import tkinter as tk # pip install tk
import win32gui # pip install pywin32
import random, math

# Direction constants
DIR_LEFT, DIR_UP, DIR_RIGHT, DIR_DOWN = range(4)
DIR_STRINGS: list(str) = [ "left", "up", "right", "down" ]

class Screenmate:
    def __init__(self, root: tk.Toplevel, settings: dict, mate_data: dict, basedir: str, control_panel: object):
        self.root: tk.Toplevel           = root
        self.settings: dict              = settings
        self.mate_data: dict             = mate_data
        self.basedir: str                = basedir
        self.control_panel: object       = control_panel

        # Put window in random position above screen
        self.x_pos: int = random.randint(0, self.root.winfo_screenwidth() - self.mate_data["width"])
        self.y_pos: int = -self.mate_data["height"] + 10

        # Window offset for sitting on edge
        self.x_ofs: int = 0
        self.y_ofs: int = 0

        self.was_grabbed: bool = False

        # HWND means Handle to a WiNDow
        self.hwnd_old: int  = 0
        self.hwnd: int      = 0
        self.root_hwnd: int = 0

        self.frame: int = 0 # Current frame

        self.animation: str = "falling"
        self.direction: int = DIR_DOWN
        self.mood: str      = self.mate_data["moods"][0]
        self.cur_image: str = ""

        # Reset velocity
        self.x_vel: int = 0
        self.y_vel: int = 0

        self.create_images()

        # Create transparent image and resize window to fit it
        self.label: tk.Label = tk.Label(self.root, bg=self.mate_data["transparent"], borderwidth=0)
        self.label.pack(fill=tk.BOTH, expand=True)

        # Add mouse binds
        self.label.bind("<ButtonPress-1>", self.start_move)
        self.label.bind("<ButtonRelease-1>", self.stop_move)
        self.label.bind("<B1-Motion>", self.do_move)
        self.label.bind("<Double-Button-3>", self.delete)

        # Window size and bring to front
        self.root.overrideredirect(True)
        self.root.geometry(f"{self.mate_data['width']}x{self.mate_data['height']}")
        self.root.lift()

        # Update thingies
        self.update_pos()
        self.update_sprite()

        # Set some window info or something
        self.root.wm_attributes("-topmost", True)
        self.root.wm_attributes("-transparentcolor", self.mate_data["transparent"])
        self.root.wm_attributes("-toolwindow", True)
        self.root.iconphoto(False, tk.PhotoImage(file=f"{basedir}/{self.mate_data['icon']}"))
        self.root.title(self.mate_data["name"])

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
            if self.animation == "jumping" and self.y_pos < 0:
                self.y_vel = 5
                self.x_vel /= 2
            
            # Apply gravity
            self.y_vel += self.mate_data["gravity"]

            # Do some movement stuff
            self.x_old = self.x_pos
            self.y_old = self.y_pos
            self.x_pos += self.x_vel
            self.y_pos += self.y_vel

            # If outside screen then wrap around
            if self.x_pos >= self.root.winfo_screenwidth(): self.x_pos = -self.mate_data["width"]
            if self.x_pos + self.mate_data["width"] < 0: self.x_pos = self.root.winfo_screenwidth()

            if self.y_pos + self.mate_data["height"] >= self.root.winfo_screenheight(): # You are on the bottom of the screen.
                self.y_pos = self.root.winfo_screenheight() - self.mate_data["height"]
                self.x_vel = 0
                self.fall()
            elif (self.x_old != self.x_pos) or (self.y_old != self.y_pos):
                # Check what window the sprite is touching
                x: int = round(self.x_pos + self.mate_data["width"] / 2 + self.x_ofs)
                y: int = round(self.y_pos + self.mate_data["height"] + self.y_ofs)
                self.hwnd_old, self.root_hwnd_old = self.hwnd, self.root_hwnd
                self.hwnd = win32gui.WindowFromPoint((x, y))

                if (self.hwnd != 0) and (self.hwnd != self.hwnd_old):
                    # Get root window
                    self.root_hwnd = self.get_root(self.hwnd)
                    
                    # If was grabbed, match old and new HWNDs
                    if self.was_grabbed:
                        self.hwnd_old, self.root_hwnd_old = self.hwnd, self.root_hwnd
                        self.was_grabbed = False

                    if self.root_hwnd != 0: # Are you touching a window?
                        # If so, is the window a window and visible?
                        if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                            self.win_rect = win32gui.GetWindowRect(self.root_hwnd)

                            # Did your feet touch the title bar?
                            if self.y_old + self.mate_data["height"] < self.win_rect[1] and self.y_pos + self.mate_data["height"] >= self.win_rect[1]:
                                self.y_pos = self.win_rect[1] - self.mate_data["height"]
                                self.fall()
                                self.x_vel = 0
                                self.root.after(1000, self.unfall)
            
            self.update_pos()
        elif self.animation != "grabbed":
            # Are you touching a window?
            if self.root_hwnd != 0 and self.y_pos + self.mate_data["height"] < self.root.winfo_screenheight():
                # If so, is the window a window and visible?
                if win32gui.IsWindow(self.root_hwnd) and win32gui.IsWindowVisible(self.root_hwnd) and not win32gui.IsIconic(self.root_hwnd):
                    rect: tuple = win32gui.GetWindowRect(self.root_hwnd)

                    # The window didn't move
                    if rect == self.win_rect:
                        x: int = round(self.x_pos + self.mate_data["width"] / 2 + self.x_ofs)
                        y: int = round(self.y_pos + self.mate_data["height"] + self.y_ofs)

                        # The window didn't move but you aren't touching it anymore, meaning it is now behind another window.
                        if self.get_root(win32gui.WindowFromPoint((x, y))) != self.root_hwnd:
                            self.y_vel = 0
                            self.set_anim("falling")
                    elif rect[1] < self.win_rect[1] + self.settings["title_glue"]: # The window moved
                        self.x_pos += rect[0] - self.win_rect[0]
                        self.y_pos = rect[1] - self.mate_data["height"]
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
                self.x_pos -= self.mate_data["walk_speed"]
                self.update_pos()

                    # You are near a window edge, reverse!
                if self.x_pos + self.mate_data["width"] / 2 < self.win_rect[0]:
                    if random.choice([0, 0, 1]) == 0:
                        self.direction = DIR_RIGHT
                    else:
                        self.animation = "falling"
                        self.x_vel = 0
                        self.y_vel = 0

                    self.update_sprite()
                
                # Wrap around screen
                if self.x_pos >= self.root.winfo_screenwidth():
                    self.x_pos = -self.mate_data["width"]
                    self.update_pos()
            
            # Walk right
            if self.direction == DIR_RIGHT:
                self.x_pos += self.mate_data["walk_speed"]
                self.update_pos()

                # You are near a window edge, reverse!
                if self.x_pos + self.mate_data["width"] / 2 > self.win_rect[3]:
                    if random.choice([0, 0, 1]) == 0:
                        self.direction = DIR_LEFT
                    else:
                        self.x_vel = 0
                        self.y_vel = 0
                        self.animation = "falling"

                    self.update_sprite()
                
                # Wrap around screen
                if self.x_pos + self.mate_data["width"] < 0:
                    self.x_pos = self.root.winfo_screenwidth()
                    self.update_pos()

        self.frame += 1

        self.root.after(16, self.tick) # Repeat 60 times per second

    def change_action(self):
        # If physics are not applied, change animation and direction
        if self.animation != "falling" and self.animation != "grabbed" and self.animation != "fallen" and self.animation != "jumping":
            old_dir: int = self.direction
            new_anim: str = random.choice(self.mate_data[self.mood]) # Randomize animation

            if new_anim == "edge" and self.y_pos + self.mate_data["height"] >= self.root.winfo_screenheight(): # Can't hang over screen edge!
                new_anim = self.animation
            
            self.direction = random.choice([DIR_LEFT, DIR_LEFT, DIR_RIGHT, DIR_RIGHT, DIR_UP, DIR_DOWN]) # More likely to go left or right than up or down

            if new_anim == "jumping":
                self.direction = random.choice([DIR_LEFT, DIR_RIGHT])
                self.x_vel, self.y_vel = (self.direction - 1) * self.mate_data["x_jump"], -self.mate_data["y_jump"]

            # No directions, set to down
            if "nodir" in self.mate_data["sprites"][self.animation]: self.direction = DIR_DOWN

            # Drop down from edge
            if self.animation == "edge" and random.choice([0, 0, 1]) == 1:
                new_anim = "falling"
                self.direction = DIR_DOWN
                self.x_vel, self.y_vel = 0, 0
            
            if self.direction != old_dir and DEBUG: print(f"Direction changed to {DIR_STRINGS[self.direction]}!")
            
            self.set_anim(new_anim)
            self.update_pos()
        
        self.root.after(random.randint(3000, 8000), self.change_action)
    
    def change_mood(self):
        if self.x_pos + self.mate_data["width"] < 0 or self.x_pos >= self.root.winfo_screenwidth(): self.mood = "outside_screen"
        else: self.mood = random.choice(self.mate_data["moods"])
        
        if DEBUG: print(f"Mood changed to {self.mood}!")
        
        self.root.after(random.randint(20000, 30000), self.change_mood)
    
    # Find the correct image for animation, direction, and frame
    def update_sprite(self):
        dir_str: str = DIR_STRINGS[self.direction]

        # If there are no directions
        if "nodir" in self.mate_data["sprites"][self.animation]: dir_str = "all"

        cur_anim_data: dict = self.mate_data["sprites"][self.animation]
        adj_frame: int      = math.floor(self.frame * (1/60) * cur_anim_data["fps"])
        spr_frame: int      = adj_frame % cur_anim_data["frames"]
        new_image: str      = cur_anim_data["directions"][dir_str][spr_frame]

        # Only update the image if it changed
        if self.cur_image != new_image:
            self.cur_image = new_image
            self.label.configure(image=self.images[self.cur_image])
            self.label.image = self.images[self.cur_image]
    
    def fall(self):
        if "fallen" in self.mate_data["sprites"]:
            self.set_anim("fallen")
            self.root.after(1000, self.unfall)
        else:
            self.set_anim("idle")
    
    # Wake up!
    def unfall(self):
        if self.animation == "fallen": self.set_anim("idle")
    
    # Load images into dictionary
    def create_images(self):
        self.images = {}

        for key in self.mate_data["sprites"].keys(): # Every animation
            for dir in self.mate_data["sprites"][key]["directions"]: # Every direction
                for i in self.mate_data["sprites"][key]["directions"][dir]: # Every frame
                    if not i in self.images:
                        self.images[i] = tk.PhotoImage(file=f"{self.basedir}/sprites/{i}")

    # Dragging has started
    def start_move(self, event: tk.Event):
        self.grab_x, self.grab_y = event.x, event.y
        self.x_vel, self.y_vel = 0, 0
        self.set_anim("grabbed")

    # You are being dragged
    def do_move(self, event: tk.Event):
        self.x_pos = event.x_root - self.grab_x
        self.y_pos = event.y_root - self.grab_y
        self.update_pos()

    # Dragging has stopped, you are now falling :D
    def stop_move(self, event: tk.Event):
        self.grab_x, self.grab_y = 0, 0
        if self.direction == 1: self.direction = 3
        self.was_grabbed = True
        self.set_anim("falling")

    # Update the window position
    def update_pos(self):
        self.root.geometry(f"+{round(self.x_pos + self.x_ofs)}+{round(self.y_pos + self.y_ofs)}")
    
    # Set the visual offset
    def set_ofs(self, x: int, y: int):
        if self.x_ofs != x or self.y_ofs != y:
            if DEBUG: print("Offset updated!")
            self.x_ofs, self.y_ofs = x, y
            self.update_pos()
    
    # Set the animation
    def set_anim(self, new_anim: str):
        if new_anim != self.animation:
            if 'offset' in self.mate_data['sprites'][new_anim]:
                self.set_ofs(0, self.mate_data['sprites'][new_anim]['offset'])
            else:
                self.set_ofs(0, 0)

            self.animation = new_anim
            if DEBUG: print(f"Animation changed to {new_anim}!")
            self.update_sprite()

    # Delete this screenmate
    def delete(self, event: tk.Event):
        self.control_panel.screenmates.remove(self)
        self.root.destroy()

    # Delete this screenmate without contacting control panel
    def delete_no_cp(self):
        self.root.destroy()

    # Get window root
    def get_root(self, hwnd: int):
        while win32gui.GetParent(hwnd) != 0:
            hwnd = win32gui.GetParent(hwnd)
        
        return hwnd
