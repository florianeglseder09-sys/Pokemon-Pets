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

TRANSPARENT_KEY = "#010203"


class AnimatedEeveeDesktopApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Pixel Evoli Desktop-Begleiter")
        self.root.geometry("330x115+40+40")
        self.root.attributes("-topmost", True)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.cache_dir = os.path.join(base_dir, "sprite_cache")
        os.makedirs(self.cache_dir, exist_ok=True)

        self.current_name = tk.StringVar(value="Evoli")
        self.status_text = tk.StringVar(value="Zustand: Gehen")

        # Zustände: "walk", "happy", "lay", "sleep"
        self.state = "walk"
        self.direction = 1   # 1 = rechts, -1 = links
        self.frame = 0
        self.walk_ticks = 0
        self.happy_ticks = 0
        self.lay_ticks = 0
        self.particles = []

        # Cache: name -> {"right": PhotoImage, "left": PhotoImage}
        self.sprite_cache = {}
        self.scale_factor = 2

        self.win_w = 240
        self.win_h = 225
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        self.bottom_y = max(10, screen_h - self.win_h - 48)
        start_x = max(10, (screen_w - self.win_w) // 2)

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

        self.load_pokemon_sprites(self.current_name.get())
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.loop()

    def build_controls(self):
        box = ttk.Frame(self.root, padding=10)
        box.pack(fill="both", expand=True)

        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=(0, 6))

        ttk.Label(row1, text="Pokémon:").pack(side="left", padx=(0, 6))
        combo = ttk.Combobox(
            row1,
            textvariable=self.current_name,
            values=list(EEVEE_DEX.keys()),
            state="readonly",
            width=15,
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", self.on_pokemon_change)

        ttk.Label(row1, textvariable=self.status_text).pack(side="right")

        row2 = ttk.Frame(box)
        row2.pack(fill="x")

        ttk.Button(row2, text="Freuen ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Hinlegen / Schlafen", command=self.start_lay_down).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Aufwecken", command=self.wake_up).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Aus", command=self.quit_app).pack(side="right")

    def on_pokemon_change(self, event=None):
        self.load_pokemon_sprites(self.current_name.get())
        self.trigger_happy()

    def remove_background_and_zoom(self, raw_img: tk.PhotoImage, flip_x: bool = False) -> tk.PhotoImage:
        """Entfernt Hintergrund/halbtransparente Ränder und skaliert scharf im Pixelstil."""
        w = raw_img.width()
        h = raw_img.height()

        cleaned = tk.PhotoImage(width=w, height=h)
        for y in range(h):
            row_tokens = []
            x_iter = range(w - 1, -1, -1) if flip_x else range(w)
            for x in x_iter:
                # In Tk gibt img.get(x, y) bei PNGs (r, g, b) zurück; Alpha prüfen wir über transparency_get
                is_trans = raw_img.transparency_get(x, y)
                if is_trans:
                    row_tokens.append("")
                    continue

                rgb = raw_img.get(x, y)
                if isinstance(rgb, tuple) and len(rgb) >= 3:
                    r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
                else:
                    parts = str(rgb).split()
                    r, g, b = (int(parts[0]), int(parts[1]), int(parts[2])) if len(parts) >= 3 else (0, 0, 0)

                hex_col = f"#{r:02x}{g:02x}{b:02x}"
                if hex_col.lower() == TRANSPARENT_KEY:
                    hex_col = "#020304"
                row_tokens.append(hex_col)

            cleaned.put("{" + " ".join(row_tokens) + "}", to=(0, y))

        return cleaned.zoom(self.scale_factor, self.scale_factor)

    def load_pokemon_sprites(self, name: str):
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
                empty = tk.PhotoImage(width=96 * self.scale_factor, height=96 * self.scale_factor)
                self.sprite_cache[name] = {"right": empty, "left": empty}
                return

        try:
            raw = tk.PhotoImage(file=local_path)
            img_right = self.remove_background_and_zoom(raw, flip_x=False)
            img_left = self.remove_background_and_zoom(raw, flip_x=True)
            self.sprite_cache[name] = {"right": img_right, "left": img_left}
        except tk.TclError:
            empty = tk.PhotoImage(width=192, height=192)
            self.sprite_cache[name] = {"right": empty, "left": empty}

    def trigger_happy(self):
        self.state = "happy"
        self.happy_ticks = 42
        self.walk_ticks = 0
        self.status_text.set("Zustand: Freuen ♥")
        for _ in range(6):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(65, 175),
                "y": random.randint(50, 95),
                "life": 32,
            })

    def start_lay_down(self):
        if self.state in ("lay", "sleep"):
            return
        self.state = "lay"
        self.lay_ticks = 22
        self.status_text.set("Zustand: Hinlegen...")

    def wake_up(self):
        self.state = "walk"
        self.walk_ticks = 0
        self.status_text.set("Zustand: Gehen")

    def quit_app(self):
        self.root.destroy()

    def on_click(self, event):
        if self.state == "sleep":
            self.wake_up()
            self.trigger_happy()
        else:
            self.trigger_happy()

    def loop(self):
        self.frame += 1

        for p in self.particles[:]:
            p["y"] -= 1.8
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        screen_w = self.root.winfo_screenwidth()
        cur_x = self.pet_win.winfo_x()

        if self.state == "happy":
            self.happy_ticks -= 1
            if self.happy_ticks <= 0:
                self.state = "walk"
                self.status_text.set("Zustand: Gehen")

        elif self.state == "walk":
            self.status_text.set("Zustand: Gehen")
            self.walk_ticks += 1

            # Nach einer Weile automatisch hinlegen und einschlafen
            if self.walk_ticks > 360 and random.random() < 0.015:
                self.start_lay_down()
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

        elif self.state == "lay":
            self.lay_ticks -= 1
            if self.lay_ticks <= 0:
                self.state = "sleep"
                self.status_text.set("Zustand: Schlafen")
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        elif self.state == "sleep":
            self.status_text.set("Zustand: Schlafen")
            if self.frame % 26 == 0:
                self.particles.append({
                    "kind": "zzz",
                    "x": 162,
                    "y": 78,
                    "life": 36,
                })
            if random.random() < 0.003:
                self.wake_up()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw()
        self.root.after(55, self.loop)

    def draw(self):
        self.canvas.delete("all")
        name = self.current_name.get()
        self.load_pokemon_sprites(name)

        dx = 0
        dy = 0

        if self.state == "walk":
            # Zweiphasige Gehbewegung (Schritt links/rechts + leichtes Auf/Ab)
            step_phase = (self.frame // 4) % 2
            dx = 3 if step_phase == 0 else -3
            dy = -5 if step_phase == 0 else 0
        elif self.state == "happy":
            # Lebhaftes Freuen mit Hüpfen und seitlichem Wackeln
            hop_phase = (self.frame // 3) % 2
            dy = -18 if hop_phase == 0 else 0
            dx = 4 if (self.frame % 6) < 3 else -4
        elif self.state == "lay":
            # Sichtbares Hinlegen: sinkt langsam auf den Boden ab
            progress = max(0.0, min(1.0, 1.0 - (self.lay_ticks / 22.0)))
            dy = int(14 * progress)
        elif self.state == "sleep":
            # Ruhiges Schlafen mit sanftem Atemrhythmus am Boden
            dy = 14 + int(math.sin(self.frame * 0.12) * 2)

        # Kleines Namensschild oben links
        self.canvas.create_rectangle(20, 10, 146, 34, fill="#1E2028", outline="#44485A", width=1)
        self.canvas.create_text(83, 22, text=name, fill="#FFFFFF", font=("Segoe UI", 10, "bold"))

        pack = self.sprite_cache.get(name)
        if pack:
            img = pack["right"] if self.direction == 1 else pack["left"]
            draw_x = self.win_w // 2 + dx
            draw_y = self.win_h - 12 + dy
            self.canvas.create_image(draw_x, draw_y, image=img, anchor="s")

        for p in self.particles:
            if p["kind"] == "heart":
                self.canvas.create_text(p["x"], p["y"], text="♥", fill="#FF3B6B", font=("Courier", 15, "bold"))
            elif p["kind"] == "zzz":
                self.canvas.create_text(p["x"], p["y"], text="Zzz", fill="#66A3FF", font=("Courier", 12, "bold"))


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = AnimatedEeveeDesktopApp(root)
        root.mainloop()
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{e}", "AnimatedEevee Fehler", 0x10)
