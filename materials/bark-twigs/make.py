#!/usr/bin/env -S uv run --quiet --with numpy --with scipy --with pillow python
"""Paints the bark of thin garden stems: bark-hydrangea (tan, peeling lengthwise), bark-twig-gray (smooth, small pale pores),
bark-twig-yellow (yellowtwig dogwood), and bark-juniper (stringy red brown strips). Tiles in both directions."""
import json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
M = pathlib.Path(__file__).resolve().parents[1]; N = 512
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def noise(seed, sy, sx): n = nd.gaussian_filter(np.random.default_rng(seed).standard_normal((N, N)), (sy, sx), mode="wrap"); return n / n.std()


def write(name, about, a, b, fiber, pores, strips, size, rough):
    c = 0.5 + 0.17 * noise(1, 26, 6) + fiber * noise(2, 34, 1.2) + 0.05 * noise(3, 2, 2); h = fiber * noise(2, 34, 1.2)
    if strips: s = noise(5, 60, 3.2) + 0.5 * noise(6, 24, 1.8); edge = np.clip(np.abs(s) / 0.18, 0, 1); c = c * (0.55 + 0.45 * edge); h = h + strips * edge
    img = rgb(a) + (rgb(b) - rgb(a)) * np.clip(c, 0, 1)[..., None]
    if pores:
        r = np.random.default_rng(9); d = np.zeros((N, N))
        for _ in range(pores): y, x = r.integers(0, N, 2); l, w = r.uniform(2, 5), r.uniform(1, 2.2); yy, xx = np.mgrid[-9:10, -9:10]; np.add.at(d, ((yy + y) % N, (xx + x) % N), np.exp(-(yy / l) ** 2 - (xx / w) ** 2))
        d = np.clip(d, 0, 1); img = img + (rgb("#d8cfb8") - img) * (0.6 * d)[..., None]; h = h + 0.15 * d
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); n = np.dstack([-gx * 2.2, gy * 2.2, np.ones((N, N))]); n /= np.linalg.norm(n, axis=2, keepdims=True); d = M / name; d.mkdir(exist_ok=True)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(d / "color.jpg", quality=90); Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(d / "normal.jpg", quality=90)
    (d / "material.json").write_text(json.dumps({"id": name, "source": "drawn by materials/bark-twigs/make.py", "license": "made for this project", "about": about, "color": "#ffffff", "size_m": [size, size], "roughness": rough, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=1) + "\n")


write("bark-hydrangea", "Tan hydrangea canes that peel lengthwise", "#8a7355", "#c3ae88", 0.16, 0, 0.5, 0.12, 0.85)
write("bark-twig-gray", "Smooth gray-brown stems of garden shrubs with pale pores", "#6d6458", "#9a9080", 0.06, 90, 0, 0.12, 0.75)
write("bark-twig-yellow", "Bright yellow-green stems of yellowtwig dogwood", "#a39a35", "#cdbd55", 0.05, 70, 0, 0.12, 0.55)
write("bark-juniper", "Stringy red-brown juniper bark in long strips", "#4e3b2e", "#8d7059", 0.18, 0, 0.9, 0.20, 0.92)
