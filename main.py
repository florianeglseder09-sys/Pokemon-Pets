import math
import os
import random
import tkinter as tk
from tkinter import ttk

TRANSPARENT_KEY = "#010203"
FRAMES_PER_ANIM = 20


class Eevee20FrameApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Evoli 20-Frame Desktop-Pet")
        self.root.geometry("330x115+40+40")
        self.root.attributes("-topmost", True)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.sheet_path = os.path.join(base_dir, "eevee_sheet.png")

        self.status_var = tk.StringVar(value="Zustand: Gehen (20 Frames)")
        self.state = "walk"       # "walk", "happy", "lay", "sleep"
        self.anim_idx = 0         # 0 .. 19
        self.direction = 1        # 1 = rechts, -1 = links
        self.walk_ticks = 0
        self.state_ticks = 0
        self.particles = []

        self.win_w = 220
        self.win_h = 200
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

        # 20 Frames je Animation laden (aus eevee_sheet.png falls vorhanden, sonst 20-Frame-Renderer)
        self.frames = self.load_20_frames_per_anim()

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

    def clean_image(self, img: tk.PhotoImage, flip_x: bool = False) -> tk.PhotoImage:
        w, h = img.width(), img.height()
        out = tk.PhotoImage(width=w, height=h)
        for y in range(h):
            tokens = []
            xs = range(w - 1, -1, -1) if flip_x else range(w)
            for x in xs:
                if img.transparency_get(x, y):
                    tokens.append("")
                    continue
                rgb = img.get(x, y)
                if isinstance(rgb, tuple) and len(rgb) >= 3:
                    r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
                else:
                    parts = str(rgb).split()
                    r, g, b = (int(parts[0]), int(parts[1]), int(parts[2])) if len(parts) >= 3 else (0, 0, 0)
                hexc = f"#{r:02x}{g:02x}{b:02x}"
                if hexc.lower() == TRANSPARENT_KEY:
                    hexc = "#020304"
                tokens.append(hexc)
            out.put("{" + " ".join(tokens) + "}", to=(0, y))
        return out

    def slice_external_sheet(self, sheet_path: str):
        """Falls ein sauberes 20x4 Sprite-Sheet als eevee_sheet.png liegt, schneidet es 20 Frames pro Zeile."""
        raw = tk.PhotoImage(file=sheet_path)
        cols = FRAMES_PER_ANIM
        rows = 4
        fw = raw.width() // cols
        fh = raw.height() // rows
        if fw < 8 or fh < 8:
            return None

        order = ["walk", "happy", "lay", "sleep"]
        result = {}
        for r_idx, state_name in enumerate(order):
            right_list = []
            left_list = []
            for c_idx in range(cols):
                cell = tk.PhotoImage(width=fw, height=fh)
                x0 = c_idx * fw
                y0 = r_idx * fh
                for y in range(fh):
                    row_vals = []
                    for x in range(fw):
                        if raw.transparency_get(x0 + x, y0 + y):
                            row_vals.append("")
                        else:
                            rgb = raw.get(x0 + x, y0 + y)
                            r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
                            hexc = f"#{r:02x}{g:02x}{b:02x}"
                            row_vals.append("#020304" if hexc.lower() == TRANSPARENT_KEY else hexc)
                    cell.put("{" + " ".join(row_vals) + "}", to=(0, y))
                zoomed_r = cell.zoom(2, 2)
                zoomed_l = self.clean_image(zoomed_r, flip_x=True)
                right_list.append(zoomed_r)
                left_list.append(zoomed_l)
            result[state_name] = {"right": right_list, "left": left_list}
        return result

    def render_eevee_frame(self, state: str, idx: int, flip_x: bool = False) -> tk.PhotoImage:
        """Erzeugt einen von 20 Animations-Frames für Evoli mit transparentem Hintergrund."""
        w, h = 96, 96
        t = (idx / FRAMES_PER_ANIM) * 2.0 * math.pi  # 0 .. 2*pi über 20 Frames

        # Bewegungs-Parameter je nach Zustand und Frame 0..19
        hop_y = 0
        body_drop = 0
        ear_tilt = 0
        tail_wag = 0
        leg_front = 0
        leg_back = 0
        closed_eyes = False
        happy_eyes = False

        if state == "walk":
            hop_y = -int(abs(math.sin(t)) * 8)
            leg_front = int(math.sin(t) * 7)
            leg_back = -int(math.sin(t) * 7)
            tail_wag = int(math.cos(t) * 5)
            ear_tilt = int(math.sin(t) * 2)
        elif state == "happy":
            hop_y = -int(abs(math.sin(t * 2.0)) * 16)
            leg_front = int(math.sin(t * 2.0) * 8)
            leg_back = int(math.cos(t * 2.0) * 8)
            tail_wag = int(math.sin(t * 3.0) * 7)
            ear_tilt = -3
            happy_eyes = True
        elif state == "lay":
            # Sanftes Absinken über die 20 Frames (0 -> 1)
            prog = min(1.0, idx / (FRAMES_PER_ANIM - 1))
            body_drop = int(prog * 14)
            leg_front = -int(prog * 7)
            leg_back = int(prog * 7)
            tail_wag = int(prog * 4)
            if prog > 0.75:
                closed_eyes = True
        elif state == "sleep":
            body_drop = 14
            breath = int(math.sin(t) * 2)
            leg_front = -7
            leg_back = 7 + breath
            tail_wag = breath
            closed_eyes = True

        # Temporären Canvas nutzen und in PhotoImage wandeln, damit Pixel sauber vorliegen
        tmp = tk.Canvas(self.root, width=w, height=h, bg="#FFFFFF", highlightthickness=0)

        cx = 50
        cy = 62 + hop_y + body_drop
        outline = "#231F20"
        fur = "#C48E52"
        fur_dark = "#87562B"
        ruff = "#F7E9C6"

        # Schweif (links vom Körper)
        tmp.create_oval(
            cx - 34, cy - 16 + tail_wag, cx - 12, cy + 4 + tail_wag,
            fill=fur, outline=outline, width=2
        )
        tmp.create_oval(
            cx - 36, cy - 18 + tail_wag, cx - 22, cy - 6 + tail_wag,
            fill=ruff, outline=outline, width=2
        )

        # Hinterbeine
        tmp.create_line(cx - 14, cy + 6, cx - 16 + leg_back, cy + 20, fill=outline, width=7, capstyle="round")
        tmp.create_line(cx - 14, cy + 6, cx - 16 + leg_back, cy + 20, fill=fur_dark, width=3, capstyle="round")

        # Körper
        tmp.create_oval(cx - 18, cy - 8, cx + 14, cy + 12, fill=fur, outline=outline, width=2)

        # Vorderbeine
        tmp.create_line(cx + 8, cy + 6, cx + 10 + leg_front, cy + 20, fill=outline, width=7, capstyle="round")
        tmp.create_line(cx + 8, cy + 6, cx + 10 + leg_front, cy + 20, fill=fur, width=3, capstyle="round")

        # Fellkragen
        tmp.create_oval(cx + 2, cy - 12, cx + 20, cy + 8, fill=ruff, outline=outline, width=2)

        # Kopf
        tmp.create_oval(cx + 4, cy - 28, cx + 28, cy - 6, fill=fur, outline=outline, width=2)

        # Ohren
        tmp.create_polygon(
            cx + 8, cy - 25, cx + 3, cy - 46 + ear_tilt, cx + 16, cy - 27,
            fill=fur, outline=outline, width=2
        )
        tmp.create_polygon(
            cx + 18, cy - 25, cx + 24, cy - 46 + ear_tilt, cx + 26, cy - 26,
            fill=fur, outline=outline, width=2
        )

        # Augen
        if closed_eyes:
            tmp.create_line(cx + 18, cy - 17, cx + 24, cy - 17, fill=outline, width=2)
        elif happy_eyes:
            tmp.create_arc(cx + 17, cy - 20, cx + 24, cy - 14, start=0, extent=180, style="arc", fill=outline, width=2)
        else:
            tmp.create_oval(cx + 19, cy - 20, cx + 23, cy - 15, fill=outline, outline="")
            tmp.create_oval(cx + 20, cy - 19, cx + 21, cy - 18, fill="#FFFFFF", outline="")

        tmp.update_idletasks()

        # In PhotoImage über PostScript/Pixel-Abfrage überführen
        img = tk.PhotoImage(width=w, height=h)
        # Einfacher, robuster Weg über temporäres EPS oder direkte Pixel-Matrix:
        # Da Tk ohne PIL kein direktes Canvas-to-PhotoImage hat, zeichnen wir direkt in PhotoImage via helper:
        tmp.destroy()
        return self._draw_direct_photoimage(state, idx, flip_x)

    def _draw_direct_photoimage(self, state: str, idx: int, flip_x: bool) -> tk.PhotoImage:
        """Zeichnet einen 20-Frame-Sprite direkt in ein PhotoImage mit echtem Alpha-Kanal."""
        scale = 2
        w, h = 96, 96
        buf = [[None for _ in range(w)] for _ in range(h)]

        def put_pixel(x, y, col):
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < w and 0 <= yi < h:
                buf[yi][xi] = col

        def fill_ellipse(x0, y0, x1, y1, fill_col, edge_col="#231F20"):
            mx = (x0 + x1) / 2.0
            my = (y0 + y1) / 2.0
            rx = max(1.0, (x1 - x0) / 2.0)
            ry = max(1.0, (y1 - y0) / 2.0)
            for y in range(int(y0) - 1, int(y1) + 2):
                for x in range(int(x0) - 1, int(x1) + 2):
                    val = ((x - mx) / rx) ** 2 + ((y - my) / ry) ** 2
                    if val <= 0.78:
                        put_pixel(x, y, fill_col)
                    elif val <= 1.05 and edge_col:
                        put_pixel(x, y, edge_col)

        def draw_thick_line(x0, y0, x1, y1, col, rad=2):
            steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
            for s in range(int(steps) + 1):
                px = x0 + (x1 - x0) * (s / steps)
                py = y0 + (y1 - y0) * (s / steps)
                for dy in range(-rad, rad + 1):
                    for dx in range(-rad, rad + 1):
                        if dx * dx + dy * dy <= rad * rad + 1:
                            put_pixel(px + dx, py + dy, col)

        t = (idx / FRAMES_PER_ANIM) * 2.0 * math.pi
        hop_y = 0
        body_drop = 0
        leg_f = 0
        leg_b = 0
        tail_w = 0
        ear_t = 0
        closed_eyes = False
        happy_eyes = False

        if state == "walk":
            hop_y = -int(abs(math.sin(t)) * 8)
            leg_f = int(math.sin(t) * 7)
            leg_b = -int(math.sin(t) * 7)
            tail_w = int(math.cos(t) * 5)
            ear_t = int(math.sin(t) * 2)
        elif state == "happy":
            hop_y = -int(abs(math.sin(t * 2.0)) * 16)
            leg_f = int(math.sin(t * 2.0) * 8)
            leg_b = int(math.cos(t * 2.0) * 8)
            tail_w = int(math.sin(t * 3.0) * 7)
            ear_t = -3
            happy_eyes = True
        elif state == "lay":
            prog = min(1.0, idx / (FRAMES_PER_ANIM - 1))
            body_drop = int(prog * 14)
            leg_f = -int(prog * 7)
            leg_b = int(prog * 7)
            tail_w = int(prog * 4)
            closed_eyes = prog > 0.75
        elif state == "sleep":
            body_drop = 14
            breath = int(math.sin(t) * 2)
            leg_f = -7
            leg_b = 7 + breath
            tail_w = breath
            closed_eyes = True

        cx = 50
        cy = 62 + hop_y + body_drop
        outline = "#231F20"
        fur = "#C48E52"
        fur_dark = "#87562B"
        ruff = "#F7E9C6"

        # Schweif
        fill_ellipse(cx - 34, cy - 16 + tail_w, cx - 12, cy + 4 + tail_w, fur, outline)
        fill_ellipse(cx - 36, cy - 18 + tail_w, cx - 22, cy - 6 + tail_w, ruff, outline)

        # Hinterbein
        draw_thick_line(cx - 14, cy + 6, cx - 16 + leg_b, cy + 20, outline, 3)
        draw_thick_line(cx - 14, cy + 6, cx - 16 + leg_b, cy + 20, fur_dark, 1)

        # Körper
        fill_ellipse(cx - 18, cy - 8, cx + 14, cy + 12, fur, outline)

        # Vorderbein
        draw_thick_line(cx + 8, cy + 6, cx + 10 + leg_f, cy + 20, outline, 3)
        draw_thick_line(cx + 8, cy + 6, cx + 10 + leg_f, cy + 20, fur, 1)

        # Kragen
        fill_ellipse(cx + 2, cy - 12, cx + 20, cy + 8, ruff, outline)

        # Kopf
        fill_ellipse(cx + 4, cy - 28, cx + 28, cy - 6, fur, outline)

        # Ohren
        for ox0, oy0, ox1, oy1, ox2, oy2 in [
            (cx + 8, cy - 25, cx + 3, cy - 46 + ear_t, cx + 16, cy - 27),
            (cx + 18, cy - 25, cx + 24, cy - 46 + ear_t, cx + 26, cy - 26),
        ]:
            min_x = min(ox0, ox1, ox2)
            max_x = max(ox0, ox1, ox2)
            min_y = min(oy0, oy1, oy2)
            max_y = max(oy0, oy1, oy2)
            for y in range(min_y - 1, max_y + 2):
                for x in range(min_x - 1, max_x + 2):
                    # Baryzentrischer Test
                    det = (oy1 - oy2) * (ox0 - ox2) + (ox2 - ox1) * (oy0 - oy2)
                    if det != 0:
                        a = ((oy1 - oy2) * (x - ox2) + (ox2 - ox1) * (y - oy2)) / det
                        b = ((oy2 - oy0) * (x - ox2) + (ox0 - ox2) * (y - oy2)) / det
                        c = 1.0 - a - b
                        if a >= -0.05 and b >= -0.05 and c >= -0.05:
                            put_pixel(x, y, fur)

        # Augen
        if closed_eyes:
            draw_thick_line(cx + 18, cy - 17, cx + 24, cy - 17, outline, 1)
        elif happy_eyes:
            draw_thick_line(cx + 18, cy - 17, cx + 21, cy - 20, outline, 1)
            draw_thick_line(cx + 21, cy - 20, cx + 24, cy - 17, outline, 1)
        else:
            fill_ellipse(cx + 19, cy - 20, cx + 23, cy - 15, outline, None)
            put_pixel(cx + 20, cy - 19, "#FFFFFF")

        img = tk.PhotoImage(width=w, height=h)
        for y in range(h):
            row_vals = []
            xs = range(w - 1, -1, -1) if flip_x else range(w)
            for x in xs:
                col = buf[y][x]
                row_vals.append("" if col is None else col)
            img.put("{" + " ".join(row_vals) + "}", to=(0, y))

        return img.zoom(scale, scale)

    def load_20_frames_per_anim(self):
        if os.path.exists(self.sheet_path):
            try:
                sliced = self.slice_external_sheet(self.sheet_path)
                if sliced:
                    return sliced
            except tk.TclError:
                pass

        frames = {}
        for state_name in ("walk", "happy", "lay", "sleep"):
            right_frames = []
            left_frames = []
            for i in range(FRAMES_PER_ANIM):
                r_img = self.render_eevee_frame(state_name, i, flip_x=False)
                l_img = self.render_eevee_frame(state_name, i, flip_x=True)
                right_frames.append(r_img)
                left_frames.append(l_img)
            frames[state_name] = {"right": right_frames, "left": left_frames}
        return frames

    def trigger_happy(self):
        self.state = "happy"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM * 2
        self.walk_ticks = 0
        self.status_var.set("Zustand: Freuen ♥ (20 Frames)")
        for _ in range(5):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(65, 155),
                "y": random.randint(45, 90),
                "life": 30,
            })

    def trigger_lay(self):
        self.state = "lay"
        self.anim_idx = 0
        self.state_ticks = FRAMES_PER_ANIM
        self.status_var.set("Zustand: Hinlegen (20 Frames)")

    def trigger_sleep(self):
        self.state = "sleep"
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

        for p in self.particles[:]:
            p["y"] -= 2
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        screen_w = self.root.winfo_screenwidth()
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
            if self.anim_idx in (4, 14):
                self.particles.append({
                    "kind": "zzz",
                    "x": 148,
                    "y": 72,
                    "life": 32,
                })
            if random.random() < 0.003:
                self.wake_up()
            self.pet_win.geometry(f"+{cur_x}+{self.bottom_y}")

        self.draw()
        self.root.after(60, self.loop)

    def draw(self):
        self.canvas.delete("all")
        pack = self.frames.get(self.state)
        if pack:
            img = pack["right"][self.anim_idx] if self.direction == 1 else pack["left"][self.anim_idx]
            self.canvas.create_image(self.win_w // 2, self.win_h - 8, image=img, anchor="s")

        for p in self.particles:
            if p["kind"] == "heart":
                self.canvas.create_text(p["x"], p["y"], text="♥", fill="#FF3B6B", font=("Courier", 15, "bold"))
            elif p["kind"] == "zzz":
                self.canvas.create_text(p["x"], p["y"], text="Zzz", fill="#66A3FF", font=("Courier", 12, "bold"))


if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = Eevee20FrameApp(root)
        root.mainloop()
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{e}", "Eevee20Frame Fehler", 0x10)
