"""Schneidet die Gemini-Sprite-Sheets in Einzelframes: assets/sprites/<pokemon>/<zustand>_<NN>.png

Aufruf:  python tools/build_atlases.py <ordner_mit_den_sheets>
Erwartete Dateien im Ordner: siehe SOURCES unten (Dateinamen anpassen).
Ergebnis: pro Pokémon ein Ordner mit walk_01.png ... sleep_20.png
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

HALF_W = 32
CELL_W = 2 * HALF_W
TOL = 85
SHADOW_ZONE = 24   # Höhe (px) des Bodenstreifens, in dem Schatten entfernt werden
MIN_BLOB = 6       # winzige Flecken (JPEG-Rauschen) unter dieser Größe löschen

# Zeilen-Bänder (y_oben, y_unten) der neuen 7 Sheets
NEW_BANDS = [("walk", 136, 216), ("happy", 296, 390), ("falling", 474, 556), ("sleep", 640, 714)]

# id -> Liste von (Datei, [(zustand, y0, y1), ...], Spaltenmitten oder None = automatisch)
EEVEE_CENTERS_1 = [62.5, 127.5, 191.5, 256.0, 319.5, 383.5, 448.0, 511.5, 575.5, 640.5,
                   703.0, 768.5, 832.5, 896.5, 960.5, 1024.5, 1088.5, 1152.5, 1216.5, 1280.0]
EEVEE_CENTERS_2 = [51.5, 119.0, 183.5, 249.0, 314.0, 379.0, 444.0, 509.0, 574.0, 639.5,
                   703.5, 770.5, 835.0, 900.5, 965.5, 1030.5, 1095.5, 1160.5, 1226.5, 1291.5]

SOURCES = {
    "eevee": [
        ("Gemini_Generated_Image_hq58mjhq58mjhq58.jpeg",
         [("walk", 150, 232), ("happy", 308, 397), ("lay", 478, 559)], EEVEE_CENTERS_1),
        ("Gemini_Generated_Image_h2pyfoh2pyfoh2py.jpeg",
         [("falling", 312, 382), ("sleep", 468, 547)], EEVEE_CENTERS_2),
    ],
    "flareon": [("Gemini_Generated_Image_ebih7hebih7hebih.jpeg", NEW_BANDS, None)],
    "glaceon": [("Gemini_Generated_Image_37vvj837vvj837vv.jpeg", NEW_BANDS, None)],
    "jolteon": [("Gemini_Generated_Image_ny2rmony2rmony2r.jpeg", NEW_BANDS, None)],
    "umbreon": [("Gemini_Generated_Image_1k8y541k8y541k8y.jpeg", NEW_BANDS, None)],
    "vaporeon": [("Gemini_Generated_Image_jjiuuqjjiuuqjjiu.jpeg", NEW_BANDS, None)],
    "sylveon": [("Gemini_Generated_Image_lyemnllyemnllyem.jpeg", NEW_BANDS, None)],
    "espeon": [("Gemini_Generated_Image_y586oiy586oiy586.jpeg", NEW_BANDS, None)],
}


def find_centers(full, bg):
    """Spaltenmitten aus den Frame-Nummern (01..20) unter der ersten Sprite-Zeile."""
    mask = np.abs(full.astype(int) - bg).sum(2) > 60
    cols = mask[219:235].sum(0)
    runs, inr = [], False
    for x, v in enumerate(cols):
        if v > 0 and not inr:
            s, inr = x, True
        if v == 0 and inr:
            runs.append((s, x))
            inr = False
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < 8:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(r)
    assert len(merged) == 20, f"{len(merged)} Spalten statt 20 gefunden"
    return [(s + e) / 2 for s, e in merged]


def remove_background(rgb, bg):
    """Flood-Fill vom Rand aus -> Alpha (255 = Figur). Entfernt auch den hellen Schatten."""
    c = rgb.astype(int)
    dist = np.abs(c - bg).sum(2)
    shadow = (c.min(2) >= 160) & ((c.max(2) - c.min(2)) <= 55)
    # Schatten gibt es nur direkt am Boden -> Regel nur im unteren Streifen anwenden,
    # damit blasse Körperteile (z. B. Feelinara) in der Luft nicht wegradiert werden.
    ground = np.zeros_like(shadow)
    ground[max(0, c.shape[0] - SHADOW_ZONE):, :] = True
    near = (dist <= TOL) | (shadow & ground)
    h, w = near.shape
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
    alpha = np.where(seen, 0, 255).astype(np.uint8)
    return remove_specks(alpha)


def remove_specks(alpha):
    """Löscht winzige freistehende Pixelgruppen."""
    h, w = alpha.shape
    visited = np.zeros((h, w), bool)
    for sy in range(h):
        for sx in range(w):
            if alpha[sy, sx] and not visited[sy, sx]:
                comp, q = [], deque([(sy, sx)])
                visited[sy, sx] = True
                while q:
                    y, x = q.popleft()
                    comp.append((y, x))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = y + dy, x + dx
                            if 0 <= ny < h and 0 <= nx < w and alpha[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                if len(comp) < MIN_BLOB:
                    for y, x in comp:
                        alpha[y, x] = 0
    return alpha


def extract(folder):
    """-> {id: [(zustand, [20 RGBA-Arrays])]}"""
    out = {}
    for pid, parts in SOURCES.items():
        rows = []
        for fname, bands, centers in parts:
            full = np.array(Image.open(os.path.join(folder, fname)).convert("RGB"))
            bg = np.median(full.reshape(-1, 3), axis=0).astype(int)
            centers = centers or find_centers(full, bg)
            for state, y0, y1 in bands:
                frames = []
                for cx in centers:
                    x0 = int(round(cx - HALF_W))
                    crop = full[y0:y1, x0:x0 + CELL_W]
                    alpha = remove_background(crop, bg)
                    frames.append(np.dstack([crop, alpha]))
                rows.append((state, frames))
        out[pid] = rows
    return out


def bounds(frames):
    top, bottom = 10 ** 6, -1
    for f in frames:
        occ = np.where((f[:, :, 3] > 0).sum(1) >= 2)[0]
        if len(occ):
            top, bottom = min(top, occ.min()), max(bottom, occ.max())
    return top, bottom


def main(folder, out_dir="assets/sprites"):
    os.makedirs(out_dir, exist_ok=True)
    data = extract(folder)
    cell_h = max(b - t + 1 for rows in data.values() for _, fr in rows for t, b in [bounds(fr)]) + 4
    for pid, rows in data.items():
        folder = os.path.join(out_dir, pid)
        os.makedirs(folder, exist_ok=True)
        for state, frames in rows:
            top, bottom = bounds(frames)
            for i, f in enumerate(frames, start=1):
                # Unterkante (Standfläche) einheitlich am Zellenboden - 2 ausrichten
                cell = np.zeros((cell_h, CELL_W, 4), np.uint8)
                seg = f[top:bottom + 1]
                y_end = cell_h - 2
                cell[y_end - seg.shape[0] + 1:y_end + 1] = seg
                Image.fromarray(cell, "RGBA").save(os.path.join(folder, f"{state}_{i:02d}.png"), optimize=True)
        print(pid, [st for st, _ in rows])
    print(f"CELL_W = {CELL_W}, CELL_H = {cell_h}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "sheets")
