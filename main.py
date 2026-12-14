import math
import os
import random
import tkinter as tk
from tkinter import ttk
from urllib.error import URLError
from urllib.request import urlopen

EEVEE_DEX = {
    "Evoli": 133,
    "Aquana": 134,
    "Blitza": 135,
    "Flamara": 136,
    "Psiana": 196,
    "Nachtara": 197,
    "Folipurba": 470,
    "Glaziola": 471,
    "Feelinara": 700,
}

SPRITE_URL_TEMPLATE = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{dex_id}.png"
)


class OriginalPixelEeveeApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Original Pixel Evoli")
        self.root.geometry("320x110+40+40")
        self.root.attributes("-topmost", True)

        self.cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprite_cache")
        os.makedirs(self.cache_dir, exist_ok=True)

        self.current_name = tk.StringVar(value="Evoli")
        self.state = "walk"  # "walk", "sleep", "happy"
        self.direction = 1   # 1 = rechts, -1 = links
        self.frame = 0
        self.walk_ticks = 0
        self.happy_ticks = 0
        self.particles = []

        # Sprite-Cache: name -> {"right": PhotoImage, "left": PhotoImage}
        self.sprite_cache = {}
        self.scale_factor = 2

        self.win_w = 240
        self.win_h = 230
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.bottom_y = max(10, screen_h - self.win_h - 48)
        start_x = max(10, (screen_w - self.win_w) // 2)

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

        # Aktuelles Pokémon laden
        self.load_pokemon_sprite(self.current_name.get())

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
            values=list(EEVEE_DEX.keys()),
            state="readonly",
            width=16,
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", self.on_pokemon_change)

        row2 = ttk.Frame(box)
        row2.pack(fill="x")

        ttk.Button(row2, text="Glücklich ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Schlafen / Wach", command=self.toggle_sleep).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Beenden", command=self.quit_app).pack(side="right")

    def on_pokemon_change(self, event=None):
        self.load_pokemon_sprite(self.current_name.get())
        self.trigger_happy()

    def load_pokemon_sprite(self, name: str):
        if name in self.sprite_cache:
            return

        dex_id = EEVEE_DEX[name]
        local_path = os.path.join(self.cache_dir, f"{dex_id}.png")

        if not os.path.exists(local_path):
            url = SPRITE_URL_TEMPLATE.format(dex_id=dex_id)
            try:
                with urlopen(url, timeout=8) as resp:
                    data = resp.read()
                with open(local_path, "wb") as f:
                    f.write(data)
            except (URLError, OSError):
                img_right = tk.PhotoImage(width=96 * self.scale_factor, height=96 * self.scale_factor)
                self.sprite_cache[name] = {"right": img_right, "left": img_right}
                return

        try:
            raw_img = tk.PhotoImage(file=local_path)
            zoomed_right = raw_img.zoom(self.scale_factor, self.scale_factor)
            zoomed_left = self.flip_horizontal(zoomed_right)
            self.sprite_cache[name] = {"right": zoomed_right, "left": zoomed_left}
        except tk.TclError:
            fallback = tk.PhotoImage(width=192, height=192)
            self.sprite_cache[name] = {"right": fallback, "left": fallback}

    @staticmethod
    def flip_horizontal(img: tk.PhotoImage) -> tk.PhotoImage:
        w = img.width()
        h = img.height()
        flipped = tk.PhotoImage(width=w, height=h)
        for y in range(h):
            row_colors = []
            for x in range(w - 1, -1, -1):
                rgba = img.get(x, y)
                if isinstance(rgba, tuple):
                    r, g, b = rgba[:3]
                    row_colors.append(f"#{r:02x}{g:02x}{b:02x}")
                else:
                    parts = str(rgba).split()
                    if len(parts) >= 3:
                        r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
                        row_colors.append(f"#{r:02x}{g:02x}{b:02x}")
                    else:
                        row_colors.append("")
            flipped.put("{" + " ".join(row_colors) + "}", to=(0, y))
        return flipped

    def trigger_happy(self):
        self.state = "happy"
        self.happy_ticks = 38
        self.walk_ticks = 0
        for _ in range(5):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(65, 165),
                "y": random.randint(45, 95),
                "life": 30,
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

                self.pet_win.geometry(f"+{nx}+{self.bottom_y}")

        elif self.state == "sleep":
            if self.frame % 26 == 0:
                self.particles.append({
                    "kind": "zzz",
                    "x": 155,
                    "y": 65,
                    "life": 34,
                })
            if random.random() < 0.003:
                self.state = "walk"
                self.walk_ticks = 0
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw()
        self.root.after(55, self.loop)

    def draw(self):
        self.canvas.delete("all")
        name = self.current_name.get()
        self.load_pokemon_sprite(name)

        offset_x = 0
        offset_y = 0

        if self.state == "walk":
            offset_y = -6 if (self.frame % 8) < 4 else 0
            offset_x = 2 if (self.frame % 8) < 4 else -2
        elif self.state == "happy":
            offset_y = -18 if (self.frame % 6) < 3 else 0
        elif self.state == "sleep":
            offset_y = 10 + int(math.sin(self.frame * 0.12) * 2)

        # Kleines Namensschild oben
        self.canvas.create_rectangle(24, 10, 150, 34, fill="#1E2028", outline="#44485A", width=1)
        self.canvas.create_text(87, 22, text=name, fill="#FFFFFF", font=("Segoe UI", 10, "bold"))

        sprite_pack = self.sprite_cache.get(name)
        if sprite_pack:
            img = sprite_pack["right"] if self.direction == 1 else sprite_pack["left"]
            draw_x = self.win_w // 2 + offset_x
            draw_y = self.win_h - 14 + offset_y
            self.canvas.create_image(draw_x, draw_y, image=img, anchor="s")

        for p in self.particles:
            if p["kind"] == "heart":
                self.canvas.create_text(p["x"], p["y"], text="♥", fill="#FF3B6B", font=("Courier", 15, "bold"))
            elif p["kind"] == "zzz":
                self.canvas.create_text(p["x"], p["y"], text="Zzz", fill="#66A3FF", font=("Courier", 12, "bold"))


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = OriginalPixelEeveeApp(root)
        root.mainloop()
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{e}", "OriginalPixelEevee Fehler", 0x10)
