#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""White and gray streaked marble-look wall tile, 0.307 pitch, stacked, hairline light grout. The streaks run another way on every tile."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, n, P = 2048, 8, 0.307; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col; t = each(n * n, 3, 4); y, x = np.mgrid[0:N, 0:N].astype(np.float32)
bend, bend2 = cloud(shape, K, 21, 0.35, 0.05, 1.8), cloud(shape, K, 22, 0.05, 0.006, 1.2); warp = lambda q: at(q, y + (0.0065 * bend + 0.0012 * bend2) * K, x)      # streaks bend a little
f = [warp(cloud(shape, K, 1, 0.4, 0.004, 1.15, 7, 24)), warp(cloud(shape, K, 2, 0.10, 0.0012, 0.75, 6, 26)), warp(cloud(shape, K, 3, 0.05, 0.0014, 0.45, 5, 22)), cloud(shape, K, 4, 0.3, 0.02, 1.4), warp(cloud(shape, K, 7, 0.25, 0.002, 0.9, 9, 22))]
band, streak, fleck, soft, vein = pieces(f, col, row, n, n, 12, (0, 90, 90, 0, 180, 270)); dens = step(-0.6, 1.6, band + 0.5 * soft); thin = np.exp(-(vein / 0.07) ** 2) * dens
level = 0.58 * band + 0.42 * streak + 0.28 * soft + 0.22 * t[i, 0]
c = ramp(level, [(-1.8, "#e2dfda"), (-0.7, "#d6d3ce"), (0.1, "#c1bfbc"), (0.9, "#a5a3a3"), (1.7, "#8e8c8e"), (2.6, "#79777b")], True); c *= (1 - 0.20 * thin - 0.34 * step(1.55, 2.5, fleck) * (0.25 + 0.75 * dens))[..., None]
d = np.minimum(np.minimum(u, px - u), np.minimum(v, py - v)) - 0.75 * mm; face = step(-0.35 * mm, 0.4 * mm, d); round_ = np.clip(d / (0.9 * mm), 0, 1); g = rgb("#cfcbc4") * (1 + 0.03 * cloud(shape, K, 9, 0.01, 0.001, 0.5))[..., None]
height = 0.00035 * round_ + 0.000010 * streak * face; no = relief(height, K, 0.5); no[..., :2] += t[i][..., 2:] * 0.0016 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
rough = face * (0.24 + 0.012 * streak + 0.012 * soft) + (1 - face) * 0.75
save("tile-marble-gray", mix(g, c, face), no, rough, (S, S), "White and gray streaked marble-look tile, 0.307 pitch, stacked, a joint crossing at uv 0, 0. Hall bath walls", texels=820, screen_reflections=False)
