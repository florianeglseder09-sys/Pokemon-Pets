"""Schneidet das 20-Frame-Sprite-Sheet in einzelne transparente PNGs.

Aufruf:  python tools/slice_sheet.py pfad/zum/sheet.jpeg
Ergebnis: assets/frames/<zustand>_<01..20>.png
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

# (Zustand, y_oben, y_unten) – Bildbereiche der vier Zeilen im Sheet
ROWS = [
    ("walk", 150, 232),
    ("happy", 308, 397),
    ("lay", 478, 559),
    ("sleep", 644, 710),
]
CENTERS = [62.5, 127.5, 191.5, 256.0, 319.5, 383.5, 448.0, 511.5, 575.5, 640.5,
           703.0, 768.5, 832.5, 896.5, 960.5, 1024.5, 1088.5, 1152.5, 1216.5, 1280.0]
HALF_W = 32
TOL = 85  # Farbabstand zum Hintergrund (inkl. beigem Schatten)


def remove_background(rgb: np.ndarray, bg: np.ndarray) -> np.ndarray:
    """Flood-Fill vom Rand aus -> Alpha-Maske (255 = Figur, 0 = Hintergrund)."""
    h, w, _ = rgb.shape
    c = rgb.astype(int)
    dist = np.abs(c - bg).sum(2)
    # Hintergrund ODER heller, unbunter Schatten (grau-beige)
    shadow = (c.min(2) >= 160) & ((c.max(2) - c.min(2)) <= 55)
    near = (dist <= TOL) | shadow
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if near[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if near[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and near[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return np.where(seen, 0, 255).astype(np.uint8)


def main(sheet_path: str, out_dir: str = "assets/frames") -> None:
    os.makedirs(out_dir, exist_ok=True)
    sheet = Image.open(sheet_path).convert("RGB")
    full = np.array(sheet)
    bg = np.median(full.reshape(-1, 3), axis=0).astype(int)
    for name, y0, y1 in ROWS:
        for i, cx in enumerate(CENTERS, start=1):
            x0 = int(round(cx - HALF_W))
            crop = full[y0:y1, x0:x0 + 2 * HALF_W]
            alpha = remove_background(crop, bg)
            # Kleine Reste (Schatten-Punkte, JPEG-Rauschen) entfernen
            rgba = np.dstack([crop, alpha])
            Image.fromarray(rgba, "RGBA").save(os.path.join(out_dir, f"{name}_{i:02d}.png"))
    print("Fertig:", out_dir)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sheet.jpeg")
