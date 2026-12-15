import os
import random
import re
import sys
import tkinter as tk
import traceback
from tkinter import messagebox, ttk

from PIL import Image, ImageOps, ImageTk

TRANSPARENT_KEY = "#010203"
SPRITE_SCALE = 3          # Pixel-Art wird 3x vergrößert (scharfe Pixel)
TICK_MS = 60              # Zeit pro Frame in Millisekunden

# Zustände = Dateipräfixe. Dateien heißen z. B. walk_01.png, walk_02.png, ...
#   walk    Gehen (Pflicht)         happy  Freuen          lay    Hinlegen
#   falling Einschlafen (1x)        sleep  Tiefschlaf (Schleife)
STATES = ("walk", "happy", "lay", "falling", "sleep")
FRAME_RE = re.compile(r"^(walk|happy|lay|falling|sleep)[_\-]?(\d+)\.png$", re.IGNORECASE)

# Anzeigenamen für bekannte Ordner (sonst name.txt im Ordner oder der Ordnername)
KNOWN_NAMES = {
    "eevee": "Evoli", "flareon": "Flamara", "glaceon": "Glaziola", "jolteon": "Blitza",
    "umbreon": "Nachtara", "vaporeon": "Aquana", "sylveon": "Feelinara", "espeon": "Psiana",
}


# ---------------------------------------------------------------- Dateien finden
def sprite_roots():
    """Suchpfade für assets/sprites. Ein Ordner NEBEN der EXE hat Vorrang
    vor dem eingebauten – so kann man Frames ohne neuen Build hinzufügen."""
    bundled = os.path.join(
        getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets", "sprites"
    )
    if getattr(sys, "frozen", False):
        external = os.path.join(os.path.dirname(sys.executable), "assets", "sprites")
    else:
        external = bundled
    roots = [bundled]
    if os.path.normcase(external) != os.path.normcase(bundled):
        roots.append(external)
    return roots


def read_frame_files(folder):
    """-> {zustand: [dateipfade, nach Nummer sortiert]}"""
    found = {}
    for fname in os.listdir(folder):
        m = FRAME_RE.match(fname)
        if m:
            found.setdefault(m.group(1).lower(), []).append((int(m.group(2)), os.path.join(folder, fname)))
    return {st: [p for _, p in sorted(items)] for st, items in found.items()}


def discover_pokemon():
    """-> {anzeigename: ordnerpfad} für jeden Ordner, der mindestens walk-Frames enthält."""
    folders = {}
    for root in sprite_roots():                  # später gefundene (extern) überschreiben
        if not os.path.isdir(root):
            continue
        for pid in os.listdir(root):
            path = os.path.join(root, pid)
            if os.path.isdir(path) and "walk" in read_frame_files(path):
                folders[pid] = path

    def display_name(pid, path):
        name_file = os.path.join(path, "name.txt")
        if os.path.exists(name_file):
            with open(name_file, encoding="utf-8") as fh:
                text = fh.read().strip()
            if text:
                return text
        return KNOWN_NAMES.get(pid, pid.replace("_", " ").replace("-", " ").title())

    known = [p for p in KNOWN_NAMES if p in folders]
    others = sorted(p for p in folders if p not in KNOWN_NAMES)
    return {display_name(p, folders[p]): folders[p] for p in known + others}


# ---------------------------------------------------------------- Frames laden
def load_pokemon(folder):
    """Lädt alle Frames eines Pokémon-Ordners.

    Rückgabe: (frames, breite, höhe) mit frames[zustand][richtung][index].
    Die Sprites schauen im Bild nach LINKS; für 'rechts' (direction = 1) wird
    gespiegelt. Tk kennt keinen Alpha-Kanal, daher werden transparente Pixel
    hart auf die Transparenzfarbe gesetzt. Fehlende Zustände werden ersetzt.
    """
    files = read_frame_files(folder)
    if "walk" not in files:
        raise FileNotFoundError(f"Keine walk_01.png usw. gefunden in:\n{folder}")
    key = tuple(int(TRANSPARENT_KEY[i:i + 2], 16) for i in (1, 3, 5))

    frames, max_w, max_h = {}, 1, 1
    for state, paths in files.items():
        frames[state] = {-1: [], 1: []}
        for path in paths:
            img = Image.open(path).convert("RGBA")
            img = img.resize((img.width * SPRITE_SCALE, img.height * SPRITE_SCALE), Image.NEAREST)
            max_w, max_h = max(max_w, img.width), max(max_h, img.height)
            for direction, im in ((-1, img), (1, ImageOps.mirror(img))):
                bg = Image.new("RGBA", im.size, key + (255,))
                alpha = im.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
                bg.paste(im, (0, 0), alpha)
                frames[state][direction].append(ImageTk.PhotoImage(bg.convert("RGB")))

    # Ersatz für fehlende Zustände
    if "happy" not in frames:
        frames["happy"] = frames["walk"]
    if "falling" not in frames:
        frames["falling"] = frames.get("sleep", frames["walk"])
    if "sleep" not in frames:
        frames["sleep"] = frames["falling"]
    # "lay" bleibt optional: ohne eigene Frames startet "Hinlegen" direkt das Einschlafen
    return frames, max_w, max_h


# ---------------------------------------------------------------- App
class PokemonPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pokémon Desktop-Pet")
        self.root.geometry("380x125+40+40")
        self.root.attributes("-topmost", True)

        self.pokemon = discover_pokemon()
        if not self.pokemon:
            roots = "\n".join(sprite_roots())
            messagebox.showerror(
                "Keine Sprites gefunden",
                "Es wurde kein Pokémon-Ordner mit walk_01.png usw. gefunden.\n"
                f"Gesucht in:\n{roots}",
            )
            raise SystemExit(1)

        self.status_var = tk.StringVar(value="Zustand: Gehen")
        first = "Evoli" if "Evoli" in self.pokemon else next(iter(self.pokemon))
        self.name_var = tk.StringVar(value=first)
        self.state = "walk"            # "walk", "happy", "lay", "sleep"
        self.sleep_phase = "falling"   # "falling" = Einschlafen (1x), "deep" = Tiefschlaf (Schleife)
        self.anim_idx = 0
        self.direction = 1             # 1 = rechts, -1 = links
        self.walk_ticks = 0
        self.state_ticks = 0

        self.screen_w = max(400, self.root.winfo_screenwidth())
        self.screen_h = max(300, self.root.winfo_screenheight())
        self.cache = {}
        self.frames, self.win_w, self.win_h = self.get_pokemon(first)
        self.bottom_y = max(10, self.screen_h - self.win_h - 48)
        start_x = max(10, (self.screen_w - self.win_w) // 2)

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
            self.pet_win, width=self.win_w, height=self.win_h,
            bg=TRANSPARENT_KEY, highlightthickness=0, bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.loop()

    # ---------- Pokémon laden / wechseln ----------
    def get_pokemon(self, name):
        if name not in self.cache:
            frames, w, h = load_pokemon(self.pokemon[name])
            self.cache[name] = (frames, w + 8, h)
        return self.cache[name]

    def on_select(self, _event=None):
        name = self.name_var.get()
        try:
            self.frames, self.win_w, self.win_h = self.get_pokemon(name)
        except Exception as exc:
            messagebox.showerror("Pokémon konnte nicht geladen werden", str(exc))
            return
        self.bottom_y = max(10, self.screen_h - self.win_h - 48)
        x = min(max(0, self.pet_win.winfo_x()), max(0, self.screen_w - self.win_w))
        self.canvas.config(width=self.win_w, height=self.win_h)
        self.pet_win.geometry(f"{self.win_w}x{self.win_h}+{x}+{self.bottom_y}")
        self.wake_up()

    # ---------- Oberfläche ----------
    def build_controls(self):
        box = ttk.Frame(self.root, padding=10)
        box.pack(fill="both", expand=True)

        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=(0, 6))
        ttk.Label(row1, text="Pokémon:").pack(side="left")
        combo = ttk.Combobox(
            row1, textvariable=self.name_var, values=list(self.pokemon), state="readonly", width=12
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
    def count(self, key):
        return len(self.frames[key][1])

    def trigger_happy(self):
        self.state = "happy"
        self.anim_idx = 0
        self.state_ticks = self.count("happy") * 2
        self.walk_ticks = 0
        self.status_var.set("Zustand: Freuen ♥")

    def trigger_lay(self):
        if "lay" not in self.frames:      # kein eigenes Hinlegen -> direkt Einschlafen
            self.trigger_sleep()
            return
        self.state = "lay"
        self.anim_idx = 0
        self.state_ticks = self.count("lay")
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
    def current_key(self):
        if self.state == "sleep":
            return "falling" if self.sleep_phase == "falling" else "sleep"
        return self.state

    def loop(self):
        self.anim_idx = (self.anim_idx + 1) % self.count(self.current_key())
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
                    nx, self.direction = 0, 1
                elif nx + self.win_w >= self.screen_w:
                    nx, self.direction = self.screen_w - self.win_w, -1
                self.pet_win.geometry(f"+{nx}+{self.bottom_y}")

        elif self.state == "lay":
            self.state_ticks -= 1
            if self.state_ticks <= 0:
                self.trigger_sleep()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        elif self.state == "sleep":
            if self.sleep_phase == "falling" and self.anim_idx == 0:
                self.sleep_phase = "deep"   # Einschlafen einmal durch -> Tiefschlaf
            if self.sleep_phase == "deep" and random.random() < 0.003:
                self.wake_up()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw_frame()
        self.root.after(TICK_MS, self.loop)

    def draw_frame(self):
        """Zeichnet den aktuellen Frame unten mittig im Fenster."""
        self.canvas.delete("all")
        key = self.current_key()
        idx = min(self.anim_idx, self.count(key) - 1)
        img = self.frames[key][self.direction][idx]
        self.canvas.create_image(self.win_w // 2, self.win_h, image=img, anchor="s")


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = PokemonPetApp(root)
        root.mainloop()
    except SystemExit:
        pass
    except Exception:
        tb = traceback.format_exc()
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{tb}", "Pokémon-Pet Fehler", 0x10)
        except Exception:
            pass
