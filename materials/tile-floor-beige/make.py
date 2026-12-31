#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Beige-gray stone-look floor tile, 13 in (0.33 grid), brown-gray grout, laid straight. Clouds of taupe, sand, and a little green, faint pits, soft edges."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, n, P = 2048, 8, 0.33; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col
f = [cloud(shape, K, 1, 0.14, 0.014, 1.5), cloud(shape, K, 2, 0.07, 0.003, 0.9), cloud(shape, K, 3, 0.25, 0.02, 1.3), cloud(shape, K, 4, 0.012, 0.0012, 0.4), cloud(shape, K, 5, 0.05, 0.004, 0.8)]
a, b, hue, fine, pit = pieces(f, col, row, n, n, 6, (0, 90, 180, 270)); t = each(n * n, 7, 3)
wob = cloud(shape, K, 8, 0.05, 0.006, 1); d = rounded(u, v, px, py, 5 * mm) - 3.6 * mm + 0.35 * mm * wob; face = step(-0.3 * mm, 0.6 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (3.5 * mm), 0, 1)) ** 2, 0, 1))
level = 0.50 * a + 0.26 * b + 0.06 * fine + 0.20 * t[i, 0]
c = ramp(level, [(-2, "#7f7469"), (-0.9, "#968a7c"), (0, "#a99d8e"), (0.9, "#b9ae9f"), (2, "#c8beb0")], True); c = mix(c, c * np.array([0.975, 1.0, 0.985], np.float32), step(0, 1.6, hue)); c = mix(c, c * np.array([1.02, 0.99, 0.955], np.float32), step(0, 1.8, -hue))
holes = step(1.35, 2.4, pit) * step(-0.2, 1.2, fine); c *= (1 - 0.16 * holes)[..., None]
sand = cloud(shape, K, 9, 0.004, 0.0009, 0.2); g = rgb("#75685c") * (1 + 0.05 * sand + 0.05 * wob)[..., None]
height = face * (0.0011 + 0.00006 * a + 0.00003 * fine - 0.00018 * holes) + 0.0009 * round_ + (1 - face) * 0.00008 * sand
no = relief(height, K, 0.6); no[..., :2] += t[i][..., 1:] * 0.0022 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
rough = face * (0.36 + 0.025 * b + 0.02 * fine + 0.15 * holes) + (1 - face) * 0.88
save("tile-floor-beige", mix(g, c, face), no, rough, (S, S), "Beige-gray stone-look tile, 0.33 grid, a joint crossing at uv 0, 0. Half bath floor", texels=800, screen_reflections=True)
