"""Spun cloth of the granite gray shades in all bedrooms: short fibers pressed into a thin felt. Run: uv run -q --with pillow --with numpy --with scipy materials/fabric-cell-granite/make.py"""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
D = pathlib.Path(__file__).resolve().parent; rng = np.random.default_rng(21); n = 1024
im = Image.new("L", (n * 3, n * 3), 0); d = ImageDraw.Draw(im)
for _ in range(8000):
    x, y, a, l = rng.random() * n, rng.random() * n, rng.normal(0, .9), rng.uniform(30, 130); c, s, v, w = np.cos(a) * l, np.sin(a) * l, int(rng.uniform(80, 255)), int(rng.integers(1, 4))
    for ox in (0, n, 2 * n):
        for oy in (0, n, 2 * n): d.line([(x + ox, y + oy), (x + ox + c, y + oy + s)], fill=v, width=w)
h = gaussian_filter(np.asarray(im, float)[n:2 * n, n:2 * n] / 255, .8, mode="wrap"); h -= h.mean()
col = np.array((104, 100, 97))[None, None] * (1 + .10 * h[..., None]); gy, gx = np.gradient(np.pad(h, 1, mode="wrap")); N = np.dstack([-gx, gy, np.ones_like(gx)])[1:-1, 1:-1]; N /= np.linalg.norm(N, axis=2, keepdims=True)
for k, a in (("color", col), ("normal", N * 127.5 + 127.5)): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(D / f"{k}.jpg", quality=91)
json.dump({"id": "fabric-cell-granite", "about": "Granite gray spun cloth of the bedroom shades. Hardly any light gets through", "source": "made for this project (materials/fabric-cell-granite/make.py)", "license": "Original work", "color": "#ffffff", "size_m": [.09, .09], "roughness": .92, "normal_strength": .4, "translucency": .002, "sheet": True, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, open(D / "material.json", "w"), indent=1)
