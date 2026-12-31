#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Tan travertine-look wall tile, 0.342 pitch, stacked: pink-beige with rust and gray clouds and patches of fine dark crackle, light gray grout."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, n, P = 2048, 8, 0.342; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col; t = each(n * n, 3, 4)
f = [cloud(shape, K, 1, 0.20, 0.016, 1.6), cloud(shape, K, 2, 0.05, 0.0025, 0.9), cloud(shape, K, 3, 0.3, 0.03, 1.7), cloud(shape, K, 4, 0.045, 0.0032, 1.0), cloud(shape, K, 5, 0.16, 0.012, 1.2), cloud(shape, K, 7, 0.01, 0.0015, 0.5)]
a, b, rust, crack, where, fine = pieces(f, col, row, n, n, 8, (0, 90, 180, 270)); patch = step(-0.1, 1.3, where); line = np.exp(-(crack / 0.13) ** 2) * patch * step(-1.8, 0.2, b); pits = step(1.0, 2.2, b) * patch
level = 0.42 * a + 0.22 * b + 0.06 * fine + 0.25 * t[i, 0]
c = ramp(level, [(-2, "#9d8875"), (-0.9, "#b39e8b"), (0, "#c4b09d"), (0.9, "#d1bfad"), (2, "#dccdbd")], True); c = mix(c, rgb("#a97c58"), 0.24 * step(0.2, 2.4, rust)); c = mix(c, rgb("#a39a91"), 0.36 * step(0.3, 2.4, -rust)); c = mix(c, rgb("#7c6654"), 0.75 * line + 0.3 * pits)
wob = cloud(shape, K, 6, 0.05, 0.006, 1); d = rounded(u, v, px, py, 3.5 * mm) - 2.3 * mm + 0.25 * mm * wob; face = step(-0.3 * mm, 0.5 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (2.8 * mm), 0, 1)) ** 2, 0, 1)); sand = cloud(shape, K, 9, 0.004, 0.0009, 0.2); g = rgb("#a9a39b") * (1 + 0.04 * sand + 0.04 * wob)[..., None]
height = 0.0009 * round_ + face * (0.00008 * a + 0.00005 * b - 0.00016 * line - 0.0001 * pits) + (1 - face) * 0.00006 * sand; no = relief(height, K, 0.7); no[..., :2] += t[i][..., 2:] * 0.0018 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
rough = face * (0.34 + 0.02 * b + 0.12 * line + 0.05 * pits) + (1 - face) * 0.85
save("tile-travertine", mix(g, c, face), no, rough, (S, S), "Tan travertine-look tile, 0.342 pitch, stacked, a joint crossing at uv 0, 0. Shower walls and soffit of the primary bath", texels=760, screen_reflections=False)
