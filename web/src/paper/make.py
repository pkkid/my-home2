"""Paper that has been in use, for the note on the fridge and the sheet with all chores (panel.css): cd web/src/paper && uv run --with numpy --with scipy --with pillow make.py
Two pictures at twice the size on the page, squares of 13 px included. The page never repeats them, so each is as high as its paper can get: the sheet is one long column on a phone."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates
S = 2
def noise(r, h, w, s): n = blur(r.standard_normal((h, w)), s, mode="wrap"); return n / n.std()
def make(name, w, h, folds, seed, ring=None, thumbs=()):
    r = np.random.default_rng(seed); W, H = w * S, h * S; y, x = np.mgrid[0:H, 0:W].astype(float)
    paper = np.array([250, 248, 239.0]) * np.ones((H, W, 1)); shade = 1 + 0.006 * noise(r, H, W, 0.7) + 0.007 * noise(r, H, W, 5) + 0.012 * noise(r, H, W, 70)
    # squares, printed a little unevenly
    dx, dy = 0.35 * noise(r, H, W, 40), 0.35 * noise(r, H, W, 40); g = 13 * S; line = np.maximum(*(np.exp(-(((q + d + g / 2) % g - g / 2) / 0.95) ** 2) for q, d in ((x, dx), (y, dy)))); print_ = np.clip(0.8 + 0.22 * noise(r, H, W, 25) + 0.1 * noise(r, H, W, 1.2), 0.25, 1.2)
    paper -= (line * print_)[..., None] * np.array([74, 48, 24.0]) * 0.62
    # creases: a light ridge beside a dark valley, worn where they cross
    for axis, at, power in folds:
        q, along = (x, y) if axis == "v" else (y, x); c = at * S + 1.6 * blur(r.standard_normal(H if axis == "v" else W), 60)[along.astype(int)] * 9; d = q - c; worn = np.clip(0.75 + 0.35 * noise(r, H, W, 9), 0.2, 1.4)
        shade += power * worn * (-0.085 * np.exp(-(d / 1.3) ** 2) + 0.05 * np.exp(-((d - 2.6) / 1.8) ** 2) - 0.035 * np.exp(-np.abs(d) / 16) * (d < 0) + 0.018 * np.exp(-np.abs(d) / 22) * (d > 0))
    # wrinkles, soft and only here and there
    n = noise(r, H, W, 34); ridge = np.exp(-(n / 0.05) ** 2) * np.clip(noise(r, H, W, 60) - 0.5, 0, 1); shade -= 0.03 * blur(ridge, 0.8); gx = np.gradient(noise(r, H, W, 45), axis=1); shade += 0.55 * gx
    paper *= shade[..., None]
    # graphite: a hand rubbed over it
    for cx, cy, lx, ly, a, power in thumbs:
        u, v = (x - cx * S) * np.cos(a) + (y - cy * S) * np.sin(a), -(x - cx * S) * np.sin(a) + (y - cy * S) * np.cos(a); s = np.exp(-(u / lx / S) ** 2 - (v / ly / S) ** 2) * np.clip(0.75 + 0.3 * noise(r, H, W, 7) + 0.22 * noise(r, H, W, 1.4), 0, 1.5); paper -= (s * power)[..., None] * np.array([44, 42, 36.0])
    # what a mug left
    if ring:
        cx, cy, R, power = ring; d = np.hypot(x - cx * S, (y - cy * S) * 1.02) - R * S + 1.4 * noise(r, H, W, 50); a = np.arctan2(y - cy * S, x - cx * S); part = np.clip(0.65 + 0.45 * np.sin(a * 1.0 + 0.8) + 0.25 * np.sin(3 * a), 0.05, 1.2); s = (np.exp(-(d / 2.6) ** 2) + 0.45 * np.exp(-((d + 7) / 7) ** 2)) * part * np.clip(0.85 + 0.25 * noise(r, H, W, 4), 0, 1.4); paper -= (s * power)[..., None] * np.array([34, 62, 98.0])
    # handled edges
    e = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / S; paper -= (np.exp(-e / 7) * np.clip(0.6 + 0.5 * noise(r, H, W, 30), 0, 1.6))[..., None] * np.array([10, 13, 20.0])
    for _ in range(int(w * h / 9000)): cx, cy, q = r.uniform(0, W), r.uniform(0, H), r.uniform(0.7, 1.7); paper -= (np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / q ** 2) * r.uniform(25, 70))[..., None]
    Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).save(name, quality=80, method=6)
if __name__ == "__main__": make("note.webp", 260, 420, [("h", 118, 1.0), ("v", 131, 0.6)], 5, (238, 236, 46, 0.42), [(70, 205, 38, 12, -0.35, 0.55), (205, 60, 26, 10, 0.5, 0.42), (120, 90, 20, 8, 0.1, 0.3)])
if __name__ == "__main__": make("sheet.webp", 1079, 1300, [("v", 361, 1.0), ("v", 722, 1.0), ("h", 262, 0.7), ("h", 786, 0.7)], 9, (985, 92, 52, 0.5), [(300, 330, 70, 16, -0.3, 0.5), (640, 150, 50, 14, 0.4, 0.42), (820, 400, 80, 20, -0.15, 0.4), (120, 450, 40, 13, 0.2, 0.4), (930, 690, 60, 15, -0.3, 0.45), (400, 900, 70, 17, 0.25, 0.4), (900, 1080, 50, 14, 0.3, 0.4)])
