import random
import tkinter as tk
from tkinter import ttk

# Legende für 24x24 Pixel-Sprites:
# '.' = transparent
# 'O' = dunkle Outline
# 'B' = Hauptfarbe (Körper/Kopf)
# 'D' = Schatten / dunkler Akzent
# 'R' = Kragen / heller Akzent
# 'A' = Spezial-Akzent (Flosse, Blatt, Eis, Band, Juwel, Ring)
# 'C' = Bäckchen (Feelinara)
# 'E' = Auge

BASE_24X24 = [
    "........................",
    "........................",
    "......OO........OO......",
    ".....OBDO......ODBO.....",
    ".....OBBO......OBBO.....",
    ".....OBBO......OBBO.....",
    "......OBBO....OBBO......",
    ".......OBBBBBBBBO.......",
    "......OBBBBBBBBAO.......",
    ".....OBBBBEBBBEBBBO.....",
    ".....OBBBBBBBBBBBBO.....",
    ".....OBBCOBBBBOCBBO.....",
    "......OBBBBBBBBBBO......",
    "....OOORRRRRRRRRRO......",
    "...OBBORRRRRRRRRRO......",
    "..OBBBORBBBBBBBBO.......",
    ".OBBBBOOBBBBBBBBO.......",
    ".OBBBBOOBBBBBBBBO.......",
    "..OOOO.OBBBBBBBBO.......",
    ".......OBBO..OBBO.......",
    ".......OBBO..OBBO.......",
    ".......OBDO..OBDO.......",
    ".......OOOO..OOOO.......",
    "........................",
]

PALETTES = {
    "Evoli": {
        "O": "#20222A",
        "B": "#C48E52",
        "D": "#7A4E26",
        "R": "#F6E8C6",
        "A": "#C48E52",
        "C": "#C48E52",
        "E": "#1A1C22",
    },
    "Aquana": {
        "O": "#182838",
        "B": "#4EBAE2",
        "D": "#247AB2",
        "R": "#EEF8FF",
        "A": "#91E0F8",
        "C": "#4EBAE2",
        "E": "#182838",
    },
    "Blitza": {
        "O": "#242214",
        "B": "#F5D634",
        "D": "#C4A218",
        "R": "#FFF8AF",
        "A": "#F5D634",
        "C": "#F5D634",
        "E": "#1A1812",
    },
    "Flamara": {
        "O": "#261812",
        "B": "#F4762A",
        "D": "#BA4418",
        "R": "#FFDA5C",
        "A": "#FFC430",
        "C": "#F4762A",
        "E": "#221610",
    },
    "Psiana": {
        "O": "#241830",
        "B": "#C498E0",
        "D": "#8E62B2",
        "R": "#C498E0",
        "A": "#E84E80",
        "C": "#C498E0",
        "E": "#9B3172",
    },
    "Nachtara": {
        "O": "#12141C",
        "B": "#343844",
        "D": "#1C1E26",
        "R": "#343844",
        "A": "#F8D644",
        "C": "#343844",
        "E": "#D92B3A",
    },
    "Folipurba": {
        "O": "#1B2914",
        "B": "#B2D65C",
        "D": "#5C9A38",
        "R": "#B2D65C",
        "A": "#48882C",
        "C": "#B2D65C",
        "E": "#283818",
    },
    "Glaziola": {
        "O": "#182B3A",
        "B": "#8AD6EC",
        "D": "#3A8ABA",
        "R": "#E8F8FF",
        "A": "#4494CC",
        "C": "#8AD6EC",
        "E": "#1E3A54",
    },
    "Feelinara": {
        "O": "#2C1822",
        "B": "#F8D8E0",
        "D": "#D68AA2",
        "R": "#F8D8E0",
        "A": "#EE5C92",
        "C": "#F591AF",
        "E": "#3A68B8",
    },
}


class PixelEeveeDesktopApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pixel Evoli Steuerung")
        self.root.geometry("315x110+40+40")
        self.root.attributes("-topmost", True)

        self.current_name = tk.StringVar(value="Evoli")
        self.state = "walk"  # "walk", "sleep", "happy"
        self.direction = 1   # 1 = rechts, -1 = links
        self.frame = 0
        self.walk_ticks = 0
        self.happy_ticks = 0
        self.particles = []

        self.pixel_size = 5
        self.sprite_px = 24 * self.pixel_size
        self.win_w = self.sprite_px + 40
        self.win_h = self.sprite_px + 45

        self.build_controls()

        self.pet_win = tk.Toplevel(self.root)
        self.pet_win.overrideredirect(True)
        self.pet_win.attributes("-topmost", True)

        self.trans_key = "#010203"
        self.pet_win.configure(bg=self.trans_key)
        try:
            self.pet_win.wm_attributes("-transparentcolor", self.trans_key)
        except tk.TclError:
            pass

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.bottom_y = max(10, screen_h - self.win_h - 48)
        start_x = max(10, (screen_w - self.win_w) // 2)
        self.pet_win.geometry(f"{self.win_w}x{self.win_h}+{start_x}+{self.bottom_y}")

        self.canvas = tk.Canvas(
            self.pet_win,
            width=self.win_w,
            height=self.win_h,
            bg=self.trans_key,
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
        row1.pack(fill="x", pady=(0, 8))

        ttk.Label(row1, text="Pokémon:").pack(side="left", padx=(0, 6))
        combo = ttk.Combobox(
            row1,
            textvariable=self.current_name,
            values=list(PALETTES.keys()),
            state="readonly",
            width=16,
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda e: self.trigger_happy())

        row2 = ttk.Frame(box)
        row2.pack(fill="x")

        ttk.Button(row2, text="Glücklich ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Schlafen / Wach", command=self.toggle_sleep).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Beenden", command=self.quit_app).pack(side="right")

    def trigger_happy(self):
        self.state = "happy"
        self.happy_ticks = 36
        self.walk_ticks = 0
        for _ in range(5):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(45, 120),
                "y": random.randint(25, 65),
                "life": 28,
            })

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "walk"
            self.walk_ticks = 0
        else:
            self.state = "sleep"

    def quit_app(self):
        self.root.destroy()

    def on_click(self, event):
        self.trigger_happy()

    def loop(self):
        self.frame += 1

        for p in self.particles[:]:
            p["y"] -= 2
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        screen_w = self.root.winfo_screenwidth()
        cur_x = self.pet_win.winfo_x()

        if self.state == "happy":
            self.happy_ticks -= 1
            if self.happy_ticks <= 0:
                self.state = "walk"

        elif self.state == "walk":
            self.walk_ticks += 1
            if self.walk_ticks > 360 and random.random() < 0.015:
                self.state = "sleep"
                self.walk_ticks = 0
            else:
                if random.random() < 0.012:
                    self.direction *= -1

                step = 4 if self.current_name.get() == "Blitza" else 3
                nx = cur_x + step * self.direction
                if nx <= 0:
                    nx = 0
                    self.direction = 1
                elif nx + self.win_w >= screen_w:
                    nx = screen_w - self.win_w
                    self.direction = -1

                # Stets fest am unteren Bildschirmrand halten
                self.pet_win.geometry(f"+{nx}+{self.bottom_y}")

        elif self.state == "sleep":
            if self.frame % 26 == 0:
                self.particles.append({
                    "kind": "zzz",
                    "x": 115,
                    "y": 42,
                    "life": 32,
                })
            if random.random() < 0.003:
                self.state = "walk"
                self.walk_ticks = 0
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw_sprite()
        self.root.after(60, self.loop)

    def build_animated_grid(self, name: str):
        grid = [list(row) for row in BASE_24X24]

        # Evolutionstypische Pixel-Akzente
        if name in ("Flamara", "Psiana", "Nachtara"):
            grid[8][12] = "A"  # Stirn-Juwel / Mondring-Akzent
        if name == "Aquana":
            grid[6][5] = "A"
            grid[6][18] = "A"
            grid[14][2] = "A"
            grid[15][1] = "A"
        if name == "Folipurba":
            grid[5][5] = "A"
            grid[5][18] = "A"
            grid[14][2] = "A"
            grid[15][1] = "A"
        if name == "Glaziola":
            grid[4][5] = "A"
            grid[4][18] = "A"
            grid[14][2] = "A"
            grid[15][1] = "A"
        if name == "Feelinara":
            grid[15][2] = "A"
            grid[17][2] = "A"
        if name == "Nachtara":
            grid[16][3] = "A"
            grid[17][3] = "A"

        # Geh- & Glücks-Animation für Beine und Schweif
        leg_shift = 0
        tail_shift = 0
        if self.state == "walk":
            leg_shift = 1 if (self.frame % 6) < 3 else -1
            tail_shift = -1 if (self.frame % 8) < 4 else 1
        elif self.state == "happy":
            leg_shift = -1 if (self.frame % 4) < 2 else 1
            tail_shift = -1

        # Beine (Zeilen 19..22) verschieben
        if leg_shift != 0:
            for r in range(19, 23):
                old_row = grid[r][:]
                grid[r] = ["."] * 24
                for c in range(24):
                    ch = old_row[c]
                    if ch != ".":
                        shift = leg_shift if c < 12 else -leg_shift
                        nc = max(0, min(23, c + shift))
                        grid[r][nc] = ch

        # Schweif (Spalten 1..3, Zeilen 14..18) bewegen
        if tail_shift != 0:
            for r in range(14, 19):
                nr = max(12, min(20, r + tail_shift))
                for c in range(1, 4):
                    ch = grid[r][c]
                    if ch != ".":
                        grid[r][c] = "."
                        grid[nr][c] = ch

        # Gesichtsausdruck beim Schlafen oder Glücklichsein
        if self.state == "sleep":
            grid[9][9] = "B"
            grid[9][14] = "B"
            grid[10][9] = "O"
            grid[10][14] = "O"
        elif self.state == "happy":
            grid[9][9] = "B"
            grid[9][14] = "B"
            grid[8][9] = "O"
            grid[8][14] = "O"
            grid[11][11] = "A"
            grid[11][12] = "A"

        # Bei Blickrichtung nach links horizontal spiegeln
        if self.direction == -1:
            grid = [list(reversed(row)) for row in grid]

        return grid

    def draw_sprite(self):
        self.canvas.delete("all")
        name = self.current_name.get()
        pal = PALETTES[name]
        grid = self.build_animated_grid(name)

        hop_px = 0
        if self.state == "walk":
            hop_px = -self.pixel_size if (self.frame % 6) < 3 else 0
        elif self.state == "happy":
            hop_px = -(self.pixel_size * 2) if (self.frame % 4) < 2 else 0
        elif self.state == "sleep":
            hop_px = self.pixel_size

        ox = 20
        oy = 25 + hop_px

        for r in range(24):
            for c in range(24):
                code = grid[r][c]
                if code == ".":
                    continue
                color = pal.get(code, "#FF00FF")
                x1 = ox + c * self.pixel_size
                y1 = oy + r * self.pixel_size
                x2 = x1 + self.pixel_size
                y2 = y1 + self.pixel_size
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline=color)

        for p in self.particles:
            if p["kind"] == "heart":
                self.canvas.create_text(p["x"], p["y"], text="♥", fill="#FF3B6B", font=("Courier", 14, "bold"))
            elif p["kind"] == "zzz":
                self.canvas.create_text(p["x"], p["y"], text="Zzz", fill="#66A3FF", font=("Courier", 11, "bold"))


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = PixelEeveeDesktopApp(root)
        root.mainloop()
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{e}", "PixelEevee Fehler", 0x10)
