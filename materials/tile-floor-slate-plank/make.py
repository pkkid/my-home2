#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Slate look porcelain, 0.61 x 0.305 m, long side along u, every other row moved by a third, narrow dark grout. Charcoal and blue gray with brown and rust clouds."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, nx, ny, PX = 2048, 6, 12, 0.61; S = nx * PX; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, nx, ny, 1 / 3); i = row * nx + col; t = each(nx * ny, 3, 6)
f = [cloud(shape, K, 1, 0.30, 0.012, 1.7, 2.2, 28), cloud(shape, K, 2, 0.16, 0.004, 1.35, 2.6, 28), cloud(shape, K, 3, 0.40, 0.04, 1.6, 1.8, 28), cloud(shape, K, 4, 0.10, 0.012, 1.5, 2, 28), cloud(shape, K, 5, 0.02, 0.002, 0.6), cloud(shape, K, 7, 0.14, 0.004, 1.2, 3.2, 28)]
a, b, hue, swell, fine, cleft = pieces(f, col, row, nx, ny, 5, (0, 180)); ridge = np.exp(-(cleft / 0.05) ** 2) * step(0.1, 1.3, b)
wob = cloud(shape, K, 6, 0.05, 0.006, 1); d = rounded(u, v, px, py, 2.5 * mm) - 1.6 * mm + 0.25 * mm * wob; face = step(-0.4 * mm, 0.6 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (3 * mm), 0, 1)) ** 2, 0, 1))
level = 0.50 * a + 0.24 * b + 0.06 * fine + 0.38 * t[i, 0]
c = ramp(level, [(-2.4, "#2f2f31"), (-1, "#47484a"), (0, "#595a5b"), (1, "#6f7072"), (2.4, "#918d88")], True)
warm = np.clip(step(-0.1, 1.5, hue + 0.55 * t[i, 1] + 0.25 * b), 0, 1); c = mix(c, c * np.array([1.10, 1.0, 0.92], np.float32), warm); c = mix(c, c * np.array([1.07, 0.97, 0.90], np.float32), step(1.0, 2.3, hue + 0.3 * a)); c *= (1 - 0.30 * ridge)[..., None]
sand = cloud(shape, K, 9, 0.004, 0.0015, 0.2); g = rgb("#4a4744") * (1 + 0.05 * sand + 0.05 * wob)[..., None]
height = 0.0007 * round_ + face * (0.00045 * swell + 0.00006 * b - 0.00016 * ridge + 0.000008 * fine) + (1 - face) * 0.00005 * sand; no = relief(height, K, 0.8); no[..., :2] += t[i][..., 2:4] * 0.002 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
save("tile-floor-slate-plank", mix(g, c, face), no, face * (0.36 + 0.04 * b + 0.03 * fine) + (1 - face) * 0.88, (S, S), "Slate look floor tile, 0.61 x 0.305, long side along u, rows offset by a third, dark grout. Kitchen, dinette, entry", texels=560, screen_reflections=True)
