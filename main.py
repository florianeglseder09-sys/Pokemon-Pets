import os
import random
import sys
import tkinter as tk
from tkinter import ttk
import traceback

from PIL import Image, ImageOps, ImageTk

TRANSPARENT_KEY = "#010203"
FRAMES_PER_ANIM = 20
SPRITE_SCALE = 3          # Pixel-Art wird 3x vergrößert (scharfe Pixel)
STATES = ("walk", "happy", "lay", "falling", "sleep")


def resource_path(rel: str) -> str:
    """Pfad zu Ressourcen – funktioniert auch in der PyInstaller-EXE."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def load_frames():
    """Lädt alle 4x20 Frames. Rückgabe: frames[zustand][richtung][index].

    Die Sprites schauen im Sheet nach LINKS. Für 'rechts' (direction = 1)
    werden sie gespiegelt. Transparenz: Pixel werden hart auf die
    Tk-Transparenzfarbe gesetzt (Tk kennt keinen Alpha-Kanal).
    """
    key = tuple(int(TRANSPARENT_KEY[i:i + 2], 16) for i in (1, 3, 5))
    frames = {}
    for state in STATES:
        frames[state] = {-1: [], 1: []}
        for i in range(1, FRAMES_PER_ANIM + 1):
            path = resource_path(os.path.join("assets", "frames", f"{state}_{i:02d}.png"))
            img = Image.open(path).convert("RGBA")
            img = img.resize((img.width * SPRITE_SCALE, img.height * SPRITE_SCALE), Image.NEAREST)
            for direction, im in ((-1, img), (1, ImageOps.mirror(img))):
                bg = Image.new("RGBA", im.size, key + (255,))
                alpha = im.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                bg.paste(im, (0, 0), alpha)
                frames[state][direction].append(ImageTk.PhotoImage(bg.convert("RGB")))
    return frames


class Eevee20FrameApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Evoli 20-Frame Desktop-Pet")
        self.root.geometry("340x115+40+40")
        self.root.attributes("-topmost", True)

        self.status_var = tk.StringVar(value="Zustand: Gehen (20 Frames)")
        self.state = "walk"       # "walk", "happy", "lay", "sleep"
        self.anim_idx = 0         # 0 .. 19
        self.direction = 1        # 1 = rechts, -1 = links
        self.walk_ticks = 0
        self.state_ticks = 0
        self.sleep_phase = "falling"   # "falling" = Einschlafen (1x), "deep" = Tiefschlaf (Schleife)

        self.win_w = 200
        self.win_h = 280
        screen_w = max(400, self.root.winfo_screenwidth())
        screen_h = max(300, self.root.winfo_screenheight())
        self.bottom_y = max(10, screen_h - self.win_h - 48)
        start_x = max(10, (screen_w - self.win_w) // 2)

        self.frames = load_frames()
        self.build_controls()

        self.pet_win = tk.Toplevel(self.root)
        self.pet_win.overrideredirect(True)
        self.pet_win.attributes("-topmost", True)
        self.pet_win.configure(bg=TRANSPARENT_KEY)

        try:
            self.pet_win.wm_attributes("-transparentcolor", TRANSPARENT_KEY)
        except tk.TclError:
            pass

        self.pet_win.geometry(f"{self.win_w}x{self.win_h}+{start_x}+{self.bottom_y}")

        self.canvas = tk.Canvas(
            self.pet_win,
            width=self.win_w,
            height=self.win_h,
            bg=TRANSPARENT_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.loop()

    def build_controls(self):
        box = ttk.Frame(self.root, padding=10)
        box.pack(fill="both", expand=True)

        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=(0, 6))
        ttk.Label(row1, text="Pokémon: Evoli (20-Frame)").pack(side="left")
        ttk.Label(row1, textvariable=self.status_var).pack(side="right")

        row2 = ttk.Frame(box)
        row2.pack(fill="x")
        ttk.Button(row2, text="Freuen ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Hinlegen", command=self.trigger_lay).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Schlafen", command=self.trigger_sleep).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Aus", command=self.quit_app).pack(side="right")

    def trigger_happy(self):
        self.state = "happy"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM * 2
        self.walk_ticks = 0
        self.status_var.set("Zustand: Freuen ♥ (20 Frames)")

    def trigger_lay(self):
        self.state = "lay"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM
        self.status_var.set("Zustand: Hinlegen (20 Frames)")

    def trigger_sleep(self):
        self.state = "sleep"
        self.sleep_phase = "falling"
        self.anim_idx = 0
        self.status_var.set("Zustand: Schlafen (20 Frames)")

    def wake_up(self):
        self.state = "walk"
        self.anim_idx = 0
        self.walk_ticks = 0
        self.status_var.set("Zustand: Gehen (20 Frames)")

    def quit_app(self):
        self.root.destroy()

    def on_click(self, event):
        if self.state in ("lay", "sleep"):
            self.wake_up()
        self.trigger_happy()

    def loop(self):
        self.anim_idx = (self.anim_idx + 1) % FRAMES_PER_ANIM

        screen_w = max(400, self.root.winfo_screenwidth())
        cur_x = self.pet_win.winfo_x()

        if self.state == "happy":
            self.state_ticks -= 1
            if self.state_ticks <= 0:
                self.wake_up()

        elif self.state == "walk":
            self.status_var.set("Zustand: Gehen (20 Frames)")
            self.walk_ticks += 1
            if self.walk_ticks > 320 and random.random() < 0.015:
                self.trigger_lay()
            else:
                if random.random() < 0.012:
                    self.direction *= -1

                nx = cur_x + 3 * self.direction
                if nx <= 0:
                    nx = 0
                    self.direction = 1
                elif nx + self.win_w >= screen_w:
                    nx = screen_w - self.win_w
                    self.direction = -1
                self.pet_win.geometry(f"+{nx}+{self.bottom_y}")

        elif self.state == "lay":
            self.state_ticks -= 1
            if self.state_ticks <= 0:
                self.trigger_sleep()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        elif self.state == "sleep":
            self.status_var.set("Zustand: Schlafen (20 Frames)")
            if self.sleep_phase == "falling" and self.anim_idx == 0:
                self.sleep_phase = "deep"   # Einschlaf-Animation einmal durch -> Tiefschlaf
            if self.sleep_phase == "deep" and random.random() < 0.003:
                self.wake_up()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw_frame()
        self.root.after(60, self.loop)

    def draw_frame(self):
        """Zeichnet den aktuellen Sprite-Frame (unten mittig am Fensterrand)."""
        self.canvas.delete("all")
        key = "falling" if (self.state == "sleep" and self.sleep_phase == "falling") else self.state
        img = self.frames[key][self.direction][self.anim_idx]
        self.canvas.create_image(self.win_w // 2, self.win_h, image=img, anchor="s")


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = Eevee20FrameApp(root)
        root.mainloop()
    except Exception:
        tb = traceback.format_exc()
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{tb}", "Eevee20Frame Fehler", 0x10)
        except Exception:
            pass
