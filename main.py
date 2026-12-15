import math
import os
import random
import tkinter as tk
from tkinter import ttk
import traceback

TRANSPARENT_KEY = "#010203"
FRAMES_PER_ANIM = 20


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
        self.particles = []

        self.win_w = 220
        self.win_h = 200
        screen_w = max(400, self.root.winfo_screenwidth())
        screen_h = max(300, self.root.winfo_screenheight())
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

        self.draw_frame()
        self.root.after(60, self.loop)

    def tx(self, cx, lx):
        return cx + lx * self.direction

    def ty(self, cy, ly):
        return cy + ly

    def draw_frame(self):
        self.canvas.delete("all")
        t = (self.anim_idx / FRAMES_PER_ANIM) * 2.0 * math.pi

        hop_y = 0
        body_drop = 0
        leg_f = 0
        leg_b = 0
        tail_w = 0
        ear_t = 0
        closed_eyes = False
        happy_eyes = False

        if self.state == "walk":
            hop_y = -int(abs(math.sin(t)) * 10)
            leg_f = int(math.sin(t) * 9)
            leg_b = -int(math.sin(t) * 9)
            tail_w = int(math.cos(t) * 6)
            ear_t = int(math.sin(t) * 3)
        elif self.state == "happy":
            hop_y = -int(abs(math.sin(t * 2.0)) * 20)
            leg_f = int(math.sin(t * 2.0) * 10)
            leg_b = int(math.cos(t * 2.0) * 10)
            tail_w = int(math.sin(t * 3.0) * 8)
            ear_t = -4
            happy_eyes = True
        elif self.state == "lay":
            prog = min(1.0, self.anim_idx / max(1, FRAMES_PER_ANIM - 1))
            body_drop = int(prog * 18)
            leg_f = -int(prog * 9)
            leg_b = int(prog * 9)
            tail_w = int(prog * 5)
            closed_eyes = prog > 0.75
        elif self.state == "sleep":
            body_drop = 18
            breath = int(math.sin(t) * 3)
            leg_f = -9
            leg_b = 9 + breath
            tail_w = breath
            closed_eyes = True

        cx = 112
        cy = 135 + hop_y + body_drop
        outline = "#231F20"
        fur = "#C48E52"
        fur_dark = "#87562B"
        ruff = "#F7E9C6"

        # Schweif
        self.canvas.create_oval(
            self.tx(cx, -52), self.ty(cy, -26 + tail_w),
            self.tx(cx, -18), self.ty(cy, 4 + tail_w),
            fill=fur, outline=outline, width=3
        )
        self.canvas.create_oval(
            self.tx(cx, -56), self.ty(cy, -30 + tail_w),
            self.tx(cx, -34), self.ty(cy, -10 + tail_w),
            fill=ruff, outline=outline, width=2
        )

        # Hinterbein
        self.canvas.create_line(
            self.tx(cx, -20), self.ty(cy, 8),
            self.tx(cx, -24 + leg_b), self.ty(cy, 28),
            fill=outline, width=10, capstyle="round"
        )
        self.canvas.create_line(
            self.tx(cx, -20), self.ty(cy, 8),
            self.tx(cx, -24 + leg_b), self.ty(cy, 28),
            fill=fur_dark, width=5, capstyle="round"
        )

        # Körper
        self.canvas.create_oval(
            self.tx(cx, -28), self.ty(cy, -12),
            self.tx(cx, 22), self.ty(cy, 18),
            fill=fur, outline=outline, width=3
        )

        # Vorderbein
        self.canvas.create_line(
            self.tx(cx, 12), self.ty(cy, 8),
            self.tx(cx, 16 + leg_f), self.ty(cy, 28),
            fill=outline, width=10, capstyle="round"
        )
        self.canvas.create_line(
            self.tx(cx, 12), self.ty(cy, 8),
            self.tx(cx, 16 + leg_f), self.ty(cy, 28),
            fill=fur, width=5, capstyle="round"
        )

        # Kragen
        self.canvas.create_oval(
            self.tx(cx, 2), self.ty(cy, -18),
            self.tx(cx, 30), self.ty(cy, 12),
            fill=ruff, outline=outline, width=2.5
        )

        # Kopf
        self.canvas.create_oval(
            self.tx(cx, 6), self.ty(cy, -42),
            self.tx(cx, 42), self.ty(cy, -8),
            fill=fur, outline=outline, width=3
        )

        # Ohren
        self.canvas.create_polygon(
            [
                self.tx(cx, 12), self.ty(cy, -38),
                self.tx(cx, 4), self.ty(cy, -70 + ear_t),
                self.tx(cx, 24), self.ty(cy, -40),
            ],
            fill=fur, outline=outline, width=2.5
        )
        self.canvas.create_polygon(
            [
                self.tx(cx, 28), self.ty(cy, -38),
                self.tx(cx, 38), self.ty(cy, -70 + ear_t),
                self.tx(cx, 40), self.ty(cy, -39),
            ],
            fill=fur, outline=outline, width=2.5
        )

        # Augen
        if closed_eyes:
            self.canvas.create_line(
                self.tx(cx, 26), self.ty(cy, -25),
                self.tx(cx, 36), self.ty(cy, -25),
                fill=outline, width=3
            )
        elif happy_eyes:
            self.canvas.create_arc(
                self.tx(cx, 25), self.ty(cy, -30),
                self.tx(cx, 36), self.ty(cy, -20),
                start=0, extent=180, style="arc", outline=outline, width=3
            )
        else:
            self.canvas.create_oval(
                self.tx(cx, 28), self.ty(cy, -30),
                self.tx(cx, 34), self.ty(cy, -22),
                fill=outline, outline=""
            )
            self.canvas.create_oval(
                self.tx(cx, 30), self.ty(cy, -28),
                self.tx(cx, 32), self.ty(cy, -26),
                fill="#FFFFFF", outline=""
            )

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
    except Exception:
        tb = traceback.format_exc()
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, f"Fehler beim Starten:\n{tb}", "Eevee20Frame Fehler", 0x10)
        except Exception:
            pass
