import math
import random
import tkinter as tk
from tkinter import ttk

EEVEE_LINEUP = {
    "Evoli": {
        "body": "#C48E52",
        "dark": "#7A4E26",
        "ruff": "#F6E8C6",
        "accent": "#C48E52",
        "ear": "eevee",
        "tail": "bushy",
        "gem": None,
        "cheek": None,
    },
    "Aquana": {
        "body": "#4EBAE2",
        "dark": "#247AB2",
        "ruff": "#EEF8FF",
        "accent": "#91E0F8",
        "ear": "fin",
        "tail": "fin",
        "gem": None,
        "cheek": None,
    },
    "Blitza": {
        "body": "#F5D634",
        "dark": "#C4A218",
        "ruff": "#FFF8AF",
        "accent": "#F5D634",
        "ear": "spiky",
        "tail": "spiky",
        "gem": None,
        "cheek": None,
    },
    "Flamara": {
        "body": "#F4762A",
        "dark": "#BA4418",
        "ruff": "#FFDA5C",
        "accent": "#FFC430",
        "ear": "eevee",
        "tail": "flame",
        "gem": "#FFDA5C",
        "cheek": None,
    },
    "Psiana": {
        "body": "#C498E0",
        "dark": "#8E62B2",
        "ruff": "#C498E0",
        "accent": "#E84E80",
        "ear": "cat_tuft",
        "tail": "fork",
        "gem": "#E84E80",
        "cheek": None,
    },
    "Nachtara": {
        "body": "#343844",
        "dark": "#1C1E26",
        "ruff": "#343844",
        "accent": "#F8D644",
        "ear": "eevee",
        "tail": "ring",
        "gem": "#F8D644",
        "cheek": None,
    },
    "Folipurba": {
        "body": "#B2D65C",
        "dark": "#5C9A38",
        "ruff": "#B2D65C",
        "accent": "#5C9A38",
        "ear": "leaf",
        "tail": "leaf",
        "gem": None,
        "cheek": None,
    },
    "Glaziola": {
        "body": "#8AD6EC",
        "dark": "#3A8ABA",
        "ruff": "#E8F8FF",
        "accent": "#4494CC",
        "ear": "long_wing",
        "tail": "blade",
        "gem": None,
        "cheek": None,
    },
    "Feelinara": {
        "body": "#F8D8E0",
        "dark": "#D68AA2",
        "ruff": "#F8D8E0",
        "accent": "#EE5C92",
        "ear": "eevee",
        "tail": "ribbon",
        "gem": None,
        "cheek": "#F591AF",
    },
}


class DesktopEeveeApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Evoli Desktop-Steuerung")
        self.root.geometry("310x115+60+60")
        self.root.attributes("-topmost", True)

        self.current_name = tk.StringVar(value="Evoli")
        self.state = "walk"  # "walk", "sleep", "happy", "drag"
        self.direction = 1
        self.frame = 0
        self.walk_ticks = 0
        self.happy_ticks = 0
        self.particles = []
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.press_x = 0
        self.press_y = 0

        self.build_control_panel()

        # Eigenes transparentes Fenster für das Pokémon
        self.pet_win = tk.Toplevel(self.root)
        self.pet_win.overrideredirect(True)
        self.pet_win.attributes("-topmost", True)

        # Transparente Farbe unter Windows festlegen
        self.trans_key = "#010203"
        self.pet_win.configure(bg=self.trans_key)
        try:
            self.pet_win.wm_attributes("-transparentcolor", self.trans_key)
        except tk.TclError:
            pass

        self.win_w = 210
        self.win_h = 185
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        start_x = max(20, (screen_w - self.win_w) // 2)
        start_y = max(20, screen_h - self.win_h - 70)
        self.pet_win.geometry(f"{self.win_w}x{self.win_h}+{start_x}+{start_y}")

        self.canvas = tk.Canvas(
            self.pet_win,
            width=self.win_w,
            height=self.win_h,
            bg=self.trans_key,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.loop()

    def build_control_panel(self):
        frame = ttk.Frame(self.root, padding=10)
        frame.pack(fill="both", expand=True)

        top_row = ttk.Frame(frame)
        top_row.pack(fill="x", pady=(0, 8))

        ttk.Label(top_row, text="Pokémon:").pack(side="left", padx=(0, 6))
        combo = ttk.Combobox(
            top_row,
            textvariable=self.current_name,
            values=list(EEVEE_LINEUP.keys()),
            state="readonly",
            width=16,
        )
        combo.pack(side="left")
        combo.bind("<<ComboboxSelected>>", lambda e: self.trigger_happy())

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill="x")

        ttk.Button(btn_row, text="Glücklich ♥", command=self.trigger_happy).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Schlafen / Wach", command=self.toggle_sleep).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Beenden", command=self.quit_app).pack(side="right")

    def trigger_happy(self):
        self.state = "happy"
        self.happy_ticks = 45
        self.walk_ticks = 0
        for _ in range(6):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(70, 145),
                "y": random.randint(55, 95),
                "life": 35,
            })

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "walk"
            self.walk_ticks = 0
        else:
            self.state = "sleep"

    def quit_app(self):
        self.root.destroy()

    def on_press(self, event):
        self.press_x = event.x_root
        self.press_y = event.y_root
        self.drag_start_x = event.x_root - self.pet_win.winfo_x()
        self.drag_start_y = event.y_root - self.pet_win.winfo_y()
        self.state = "drag"

    def on_drag(self, event):
        if self.state == "drag":
            nx = event.x_root - self.drag_start_x
            ny = event.y_root - self.drag_start_y
            self.pet_win.geometry(f"+{nx}+{ny}")

    def on_release(self, event):
        moved = math.hypot(event.x_root - self.press_x, event.y_root - self.press_y)
        if moved < 6:
            self.trigger_happy()
        else:
            self.state = "walk"

    def loop(self):
        self.frame += 1

        for p in self.particles[:]:
            p["y"] -= 1.5
            p["x"] += math.sin(self.frame * 0.35 + p["life"]) * 1.1
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        cur_x = self.pet_win.winfo_x()
        cur_y = self.pet_win.winfo_y()

        if self.state == "happy":
            self.happy_ticks -= 1
            if self.happy_ticks <= 0:
                self.state = "walk"

        elif self.state == "walk":
            self.walk_ticks += 1
            if self.walk_ticks > 380 and random.random() < 0.015:
                self.state = "sleep"
                self.walk_ticks = 0
            else:
                if random.random() < 0.012:
                    self.direction *= -1

                speed = 4 if self.current_name.get() == "Blitza" else 3
                nx = cur_x + speed * self.direction
                if nx <= 0:
                    nx = 0
                    self.direction = 1
                elif nx + self.win_w >= screen_w:
                    nx = screen_w - self.win_w
                    self.direction = -1

                ground_y = screen_h - self.win_h - 55
                ny = cur_y
                if ny < ground_y:
                    ny = min(ground_y, ny + 12)
                elif ny > ground_y:
                    ny = ground_y

                self.pet_win.geometry(f"+{nx}+{ny}")

        elif self.state == "sleep":
            if self.frame % 28 == 0:
                self.particles.append({
                    "kind": "zzz",
                    "x": 128,
                    "y": 72,
                    "life": 40,
                })
            if random.random() < 0.003:
                self.state = "walk"
                self.walk_ticks = 0

        self.draw_pet()
        self.root.after(45, self.loop)

    def tx(self, cx, lx):
        return cx + lx * self.direction

    def ty(self, cy, ly):
        return cy + ly

    def draw_pet(self):
        self.canvas.delete("all")
        name = self.current_name.get()
        spec = EEVEE_LINEUP[name]

        hop = 0
        sleep_drop = 0
        if self.state == "walk":
            hop = -abs(math.sin(self.frame * 0.45)) * 5
        elif self.state == "happy":
            hop = -abs(math.sin(self.frame * 0.7)) * 16
        elif self.state == "sleep":
            sleep_drop = 10 + int(math.sin(self.frame * 0.12) * 2)

        # Namensschild
        self.canvas.create_rectangle(14, 10, 145, 34, fill="#1E2028", outline="#44485A", width=1)
        self.canvas.create_text(79, 22, text=name, fill="#FFFFFF", font=("Segoe UI", 10, "bold"))

        # Bodenschatten
        self.canvas.create_oval(62, 154, 152, 170, fill="#2A2D36", outline="")

        cx = 108
        cy = 124 + int(hop) + sleep_drop
        outline = "#22252A"

        # Bein-Schwung
        phase = self.frame * 0.45 if self.state == "walk" else 0.0
        if self.state == "sleep":
            leg_angles = [18, 18, -18, -18]
        elif self.state == "happy":
            s = math.sin(self.frame * 0.7) * 14
            leg_angles = [s, -s, -s, s]
        else:
            leg_angles = [
                math.sin(phase) * 12,
                math.sin(phase + math.pi) * 12,
                math.sin(phase + math.pi) * 11,
                math.sin(phase) * 11,
            ]

        def draw_leg(lx, ly, swing, col):
            x1 = self.tx(cx, lx)
            y1 = self.ty(cy, ly)
            x2 = self.tx(cx, lx + swing * 0.4)
            y2 = self.ty(cy, ly + 20)
            self.canvas.create_line(x1, y1, x2, y2, fill=outline, width=12, capstyle="round")
            self.canvas.create_line(x1, y1, x2, y2, fill=col, width=7, capstyle="round")

        # Hinterbeine
        draw_leg(-18, 6, leg_angles[2], spec["dark"])
        draw_leg(-12, 7, leg_angles[3], spec["body"])

        # Schweif
        t = spec["tail"]
        if t == "bushy":
            self.canvas.create_oval(
                self.tx(cx, -50), self.ty(cy, -26),
                self.tx(cx, -20), self.ty(cy, -4),
                fill=spec["body"], outline=outline, width=2.5
            )
            self.canvas.create_oval(
                self.tx(cx, -52), self.ty(cy, -28),
                self.tx(cx, -36), self.ty(cy, -14),
                fill=spec["ruff"], outline=outline, width=2
            )
        elif t == "fin":
            pts = [
                self.tx(cx, -22), self.ty(cy, -4),
                self.tx(cx, -56), self.ty(cy, -22),
                self.tx(cx, -48), self.ty(cy, 2),
                self.tx(cx, -56), self.ty(cy, 16),
                self.tx(cx, -22), self.ty(cy, 5),
            ]
            self.canvas.create_polygon(pts, fill=spec["accent"], outline=outline, width=2.5)
        elif t == "spiky":
            pts = [
                self.tx(cx, -22), self.ty(cy, -2),
                self.tx(cx, -50), self.ty(cy, -18),
                self.tx(cx, -40), self.ty(cy, -3),
                self.tx(cx, -54), self.ty(cy, 6),
                self.tx(cx, -22), self.ty(cy, 5),
            ]
            self.canvas.create_polygon(pts, fill=spec["body"], outline=outline, width=2.5)
        elif t == "flame":
            self.canvas.create_oval(
                self.tx(cx, -44), self.ty(cy, -16),
                self.tx(cx, -20), self.ty(cy, 2),
                fill=spec["body"], outline=outline, width=2.5
            )
            self.canvas.create_oval(
                self.tx(cx, -56), self.ty(cy, -24),
                self.tx(cx, -38), self.ty(cy, -4),
                fill=spec["accent"], outline=outline, width=2
            )
        elif t == "fork":
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, -2),
                self.tx(cx, -46), self.ty(cy, -16),
                fill=outline, width=7, capstyle="round"
            )
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, 2),
                self.tx(cx, -46), self.ty(cy, 14),
                fill=outline, width=7, capstyle="round"
            )
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, -2),
                self.tx(cx, -46), self.ty(cy, -16),
                fill=spec["body"], width=3, capstyle="round"
            )
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, 2),
                self.tx(cx, -46), self.ty(cy, 14),
                fill=spec["body"], width=3, capstyle="round"
            )
        elif t == "ring":
            self.canvas.create_oval(
                self.tx(cx, -46), self.ty(cy, -18),
                self.tx(cx, -20), self.ty(cy, 0),
                fill=spec["body"], outline=outline, width=2.5
            )
            self.canvas.create_oval(
                self.tx(cx, -39), self.ty(cy, -14),
                self.tx(cx, -27), self.ty(cy, -4),
                fill="", outline=spec["accent"], width=2.5
            )
        elif t == "leaf":
            self.canvas.create_oval(
                self.tx(cx, -50), self.ty(cy, -18),
                self.tx(cx, -20), self.ty(cy, -2),
                fill=spec["accent"], outline=outline, width=2.5
            )
        elif t == "blade":
            pts = [
                self.tx(cx, -22), self.ty(cy, -2),
                self.tx(cx, -52), self.ty(cy, -15),
                self.tx(cx, -44), self.ty(cy, 0),
                self.tx(cx, -52), self.ty(cy, 14),
                self.tx(cx, -22), self.ty(cy, 4),
            ]
            self.canvas.create_polygon(pts, fill=spec["accent"], outline=outline, width=2.5)
        elif t == "ribbon":
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, -2),
                self.tx(cx, -46), self.ty(cy, -14),
                fill=spec["accent"], width=4, capstyle="round"
            )
            self.canvas.create_line(
                self.tx(cx, -20), self.ty(cy, 4),
                self.tx(cx, -44), self.ty(cy, 14),
                fill=spec["accent"], width=4, capstyle="round"
            )

        # Rumpf
        self.canvas.create_oval(
            self.tx(cx, -26), self.ty(cy, -12),
            self.tx(cx, 20), self.ty(cy, 12),
            fill=spec["body"], outline=outline, width=2.5
        )

        # Vorderbeine
        draw_leg(8, 6, leg_angles[0], spec["dark"])
        draw_leg(14, 7, leg_angles[1], spec["body"])

        # Halskrause
        self.canvas.create_oval(
            self.tx(cx, 2), self.ty(cy, -16),
            self.tx(cx, 24), self.ty(cy, 6),
            fill=spec["ruff"], outline=outline, width=2.2
        )

        # Kopf
        self.canvas.create_oval(
            self.tx(cx, 4), self.ty(cy, -36),
            self.tx(cx, 36), self.ty(cy, -8),
            fill=spec["body"], outline=outline, width=2.5
        )

        # Ohren
        ear_h = {
            "eevee": -56,
            "fin": -52,
            "spiky": -58,
            "cat_tuft": -54,
            "leaf": -50,
            "long_wing": -58,
        }.get(spec["ear"], -56)

        ear_col = spec["accent"] if spec["ear"] in ("fin", "leaf", "long_wing") else spec["body"]

        pts_ear1 = [
            self.tx(cx, 12), self.ty(cy, -32),
            self.tx(cx, 5), self.ty(cy, ear_h),
            self.tx(cx, 22), self.ty(cy, -35),
        ]
        pts_ear2 = [
            self.tx(cx, 24), self.ty(cy, -32),
            self.tx(cx, 32), self.ty(cy, ear_h),
            self.tx(cx, 35), self.ty(cy, -34),
        ]
        self.canvas.create_polygon(pts_ear1, fill=ear_col, outline=outline, width=2.3)
        self.canvas.create_polygon(pts_ear2, fill=ear_col, outline=outline, width=2.3)

        # Stirn-Juwel
        if spec["gem"]:
            self.canvas.create_oval(
                self.tx(cx, 21), self.ty(cy, -33),
                self.tx(cx, 27), self.ty(cy, -27),
                fill=spec["gem"], outline=outline, width=1.5
            )

        # Gesichtszustand
        if self.state == "sleep":
            self.canvas.create_arc(
                self.tx(cx, 21), self.ty(cy, -25),
                self.tx(cx, 31), self.ty(cy, -19),
                start=180, extent=180, style="arc", outline="#202228", width=2.4
            )
        elif self.state == "happy":
            self.canvas.create_arc(
                self.tx(cx, 21), self.ty(cy, -26),
                self.tx(cx, 31), self.ty(cy, -18),
                start=0, extent=180, style="arc", outline="#202228", width=2.5
            )
            self.canvas.create_arc(
                self.tx(cx, 23), self.ty(cy, -19),
                self.tx(cx, 31), self.ty(cy, -12),
                start=180, extent=180, fill="#EB5569", outline="#202228", width=1.8
            )
        else:
            eye_fill = "#9B417D" if name == "Psiana" else "#D23741" if name == "Nachtara" else "#1D2026"
            self.canvas.create_oval(
                self.tx(cx, 23), self.ty(cy, -26),
                self.tx(cx, 29), self.ty(cy, -18),
                fill=eye_fill, outline=""
            )
            self.canvas.create_oval(
                self.tx(cx, 25), self.ty(cy, -25),
                self.tx(cx, 27), self.ty(cy, -22),
                fill="#FFFFFF", outline=""
            )

        if spec["cheek"]:
            self.canvas.create_oval(
                self.tx(cx, 15), self.ty(cy, -18),
                self.tx(cx, 21), self.ty(cy, -13),
                fill=spec["cheek"], outline=""
            )

        # Partikel (Herzen & Zzz)
        for p in self.particles:
            if p["kind"] == "heart":
                self.canvas.create_text(p["x"], p["y"], text="♥", fill="#E83E6A", font=("Segoe UI", 16, "bold"))
            elif p["kind"] == "zzz":
                self.canvas.create_text(p["x"], p["y"], text="Zzz", fill="#4B7DEB", font=("Segoe UI", 12, "bold"))



if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = DesktopEeveeApp(root)
        root.mainloop()
    except Exception as e:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{e}", "PokemonDesktopPet Fehler", 0x10)
