import os
import random
import sys
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

from PIL import Image, ImageOps, ImageTk

TRANSPARENT_KEY = "#010203"
FRAMES_PER_ANIM = 20
SPRITE_SCALE = 3          # Pixel-Art wird 3x vergrößert (scharfe Pixel)

# Größe einer Zelle im Sprite-Atlas (passend zu tools/build_atlases.py)
CELL_W = 64
CELL_H = 90

# Anzeigename -> Dateiname in assets/sprites/<id>.png
POKEMON = {
    "Evoli": "eevee",
    "Flamara": "flareon",
    "Glaziola": "glaceon",
    "Blitza": "jolteon",
    "Nachtara": "umbreon",
    "Aquana": "vaporeon",
    "Feelinara": "sylveon",
    "Psiana": "espeon",
}

# Zeilenreihenfolge im Atlas (Evoli hat zusätzlich eine "Hinlegen"-Zeile)
STATES_4 = ("walk", "happy", "falling", "sleep")
STATES_5 = ("walk", "happy", "lay", "falling", "sleep")


def resource_path(rel: str) -> str:
    """Pfad zu Ressourcen – funktioniert auch in der PyInstaller-EXE."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def load_pokemon(pid: str):
    """Lädt den Atlas eines Pokémon. Rückgabe: frames[zustand][richtung][index].

    Die Sprites schauen im Atlas nach LINKS. Für 'rechts' (direction = 1)
    werden sie gespiegelt. Tk kennt keinen Alpha-Kanal, deshalb werden
    transparente Pixel hart auf die Transparenzfarbe gesetzt.
    """
    path = resource_path(os.path.join("assets", "sprites", f"{pid}.png"))
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Sprite-Datei fehlt: assets/sprites/{pid}.png\n"
            "Bitte den kompletten Ordner 'assets' hochladen bzw. neu bauen."
        )
    atlas = Image.open(path).convert("RGBA")
    rows = atlas.height // CELL_H
    states = STATES_5 if rows == 5 else STATES_4
    key = tuple(int(TRANSPARENT_KEY[i:i + 2], 16) for i in (1, 3, 5))

    frames = {}
    for r, state in enumerate(states):
        frames[state] = {-1: [], 1: []}
        for i in range(FRAMES_PER_ANIM):
            cell = atlas.crop((i * CELL_W, r * CELL_H, (i + 1) * CELL_W, (r + 1) * CELL_H))
            cell = cell.resize((CELL_W * SPRITE_SCALE, CELL_H * SPRITE_SCALE), Image.NEAREST)
            for direction, im in ((-1, cell), (1, ImageOps.mirror(cell))):
                bg = Image.new("RGBA", im.size, key + (255,))
                alpha = im.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                bg.paste(im, (0, 0), alpha)
                frames[state][direction].append(ImageTk.PhotoImage(bg.convert("RGB")))
    return frames


class PokemonPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pokémon Desktop-Pet")
        self.root.geometry("380x125+40+40")
        self.root.attributes("-topmost", True)

        self.status_var = tk.StringVar(value="Zustand: Gehen")
        self.name_var = tk.StringVar(value="Evoli")
        self.state = "walk"            # "walk", "happy", "lay", "sleep"
        self.sleep_phase = "falling"   # "falling" = Einschlafen (1x), "deep" = Tiefschlaf (Schleife)
        self.anim_idx = 0              # 0 .. 19
        self.direction = 1             # 1 = rechts, -1 = links
        self.walk_ticks = 0
        self.state_ticks = 0

        self.win_w = CELL_W * SPRITE_SCALE + 8
        self.win_h = CELL_H * SPRITE_SCALE
        screen_w = max(400, self.root.winfo_screenwidth())
        screen_h = max(300, self.root.winfo_screenheight())
        self.bottom_y = max(10, screen_h - self.win_h - 48)
        start_x = max(10, (screen_w - self.win_w) // 2)

        self.cache = {}
        self.frames = self.get_frames("eevee")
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

    # ---------- Pokémon laden / wechseln ----------
    def get_frames(self, pid: str):
        if pid not in self.cache:
            self.cache[pid] = load_pokemon(pid)
        return self.cache[pid]

    def on_select(self, _event=None):
        name = self.name_var.get()
        try:
            self.frames = self.get_frames(POKEMON[name])
        except Exception as exc:  # fehlende Datei o. Ä.
            messagebox.showerror("Pokémon konnte nicht geladen werden", str(exc))
            return
        self.wake_up()

    # ---------- Oberfläche ----------
    def build_controls(self):
        box = ttk.Frame(self.root, padding=10)
        box.pack(fill="both", expand=True)

        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=(0, 6))
        ttk.Label(row1, text="Pokémon:").pack(side="left")
        combo = ttk.Combobox(
            row1, textvariable=self.name_var, values=list(POKEMON), state="readonly", width=12
        )
        combo.pack(side="left", padx=(6, 0))
        combo.bind("<<ComboboxSelected>>", self.on_select)
        ttk.Label(row1, textvariable=self.status_var).pack(side="right")

        row2 = ttk.Frame(box)
        row2.pack(fill="x")
        ttk.Button(row2, text="Freuen ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Hinlegen", command=self.trigger_lay).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Schlafen", command=self.trigger_sleep).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Aus", command=self.quit_app).pack(side="right")

    # ---------- Zustände ----------
    def trigger_happy(self):
        self.state = "happy"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM * 2
        self.walk_ticks = 0
        self.status_var.set("Zustand: Freuen ♥")

    def trigger_lay(self):
        # Evoli hat eine eigene Hinlege-Animation, die anderen legen sich beim Einschlafen hin.
        if "lay" not in self.frames:
            self.trigger_sleep()
            return
        self.state = "lay"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM
        self.status_var.set("Zustand: Hinlegen")

    def trigger_sleep(self):
        self.state = "sleep"
        self.sleep_phase = "falling"
        self.anim_idx = 0
        self.status_var.set("Zustand: Schlafen")

    def wake_up(self):
        self.state = "walk"
        self.anim_idx = 0
        self.walk_ticks = 0
        self.status_var.set("Zustand: Gehen")

    def quit_app(self):
        self.root.destroy()

    def on_click(self, event):
        if self.state in ("lay", "sleep"):
            self.wake_up()
        self.trigger_happy()

    # ---------- Hauptschleife ----------
    def loop(self):
        self.anim_idx = (self.anim_idx + 1) % FRAMES_PER_ANIM

        screen_w = max(400, self.root.winfo_screenwidth())
        cur_x = self.pet_win.winfo_x()

        if self.state == "happy":
            self.state_ticks -= 1
            if self.state_ticks <= 0:
                self.wake_up()

        elif self.state == "walk":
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
        app = PokemonPetApp(root)
        root.mainloop()
    except Exception:
        tb = traceback.format_exc()
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{tb}", "Pokémon-Pet Fehler", 0x10)
        except Exception:
            pass
