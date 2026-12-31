"""Draws the ribbed knit of a soft heather gray sweater: raised ribs of small V-shaped stitches with sunken gaps. Ribs run along v. One repeat is RIBS ribs wide.

    uv run -q --with pillow --with numpy --with scipy materials/knit-sleeve-gray/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d
HERE, N, SIZE, RIBS = pathlib.Path(__file__).resolve().parent, 1024, 0.080, 20; COLS, ROWS, MEAN = RIBS * 3, 46, "#8f8f92"      # two columns that stand out and one that sinks
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[k:k + 2], 16) for k in (1, 3, 5)]) / 255); srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1))
def noise(s, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), s, mode="wrap"); return a / a.std()
y, x = np.mgrid[0:N, 0:N].astype(float); u, v = (x + noise(10, 1) * 1.2) / N * COLS, (y + noise(10, 2) * 1.4) / N * ROWS; h, fiber = np.zeros((N, N)), np.zeros((N, N)); cw, rh = SIZE / COLS, SIZE / ROWS; col, row = np.floor(u), np.floor(v)
for side in (-1, 1):
    lean = np.radians(24) * side; dx = ((u - col) - .5) * cw - side * .24 * cw
    for k in (-1, 0, 1):
        dy = ((v - row) - .5 - k) * rh; along, across = dy * np.cos(lean) - dx * np.sin(lean), dx * np.cos(lean) + dy * np.sin(lean); q, w = along / (rh * .95), across / (cw * .27); r = np.sqrt(np.clip(1 - w ** 2 - np.abs(q) ** 3, 0, 1)) * (.9 - .2 * q); m = r > h; h = np.where(m, r, h); fiber = np.where(m, np.sin((w * 1.2 + q * 2) * 5), fiber)
rib = 0.5 - 0.5 * np.cos((u / 3 % 1) * 2 * np.pi); rib = np.clip(rib * 1.35, 0, 1) ** 0.8                                     # 0 in the gap, 1 on the rib
fuzz, tuft = noise(.7, 3), noise(1.6, 9); shade = (.62 + .38 * np.clip(h, 0, 1) ** .8) * (.66 + .34 * rib); heather = gaussian_filter1d(np.random.default_rng(4).normal(size=(N, N)), 5, axis=0, mode="wrap"); heather = gaussian_filter1d(heather, 1.2, axis=1, mode="wrap"); heather /= heather.std()
tone = shade * np.exp(.075 * heather + .05 * noise(4, 5) + .03 * noise(30, 6) + .05 * fuzz + .02 * fiber); c = lin(MEAN) * tone[..., None] * (1 + np.dstack([.012 * heather, 0 * heather, -.014 * heather])); c *= lin(MEAN) / c.mean((0, 1))
z = gaussian_filter(np.clip(h, 0, 1) + .05 * fiber + .08 * tuft + .05 * fuzz, .8, mode="wrap") * .00042 + rib * .00085; px = SIZE / N; gx, gy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2 / px, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0); Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.93 - .05 * h, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
json.dump({"id": "knit-sleeve-gray", "source": "drawn by make.py in this folder", "license": "made for this project", "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}, "size_m": [SIZE, SIZE], "sheen": 0.35, "sheen_color": "#c9c9cc", "sheen_roughness": 0.55}, open(HERE / "material.json", "w"), indent=1)
