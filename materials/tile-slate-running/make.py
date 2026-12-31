#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Split slate wall tile, 0.152 x 0.076 m, running bond: charcoal, green gray, brown, a few rust ones, uneven faces, gray brown grout."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, nx, ny, PX = 2048, 10, 20, 0.1545; S = nx * PX; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, nx, ny, 0.5); i = row * nx + col; t = each(nx * ny, 11, 6); r = np.random.default_rng(8).random(nx * ny)[i]
f = [cloud(shape, K, 1, 0.12, 0.006, 1.6, 2.0, 12), cloud(shape, K, 2, 0.06, 0.002, 1.2, 2.4, 12), cloud(shape, K, 3, 0.10, 0.012, 1.4), cloud(shape, K, 4, 0.05, 0.003, 1.2, 1.8, 12), cloud(shape, K, 5, 0.006, 0.0008, 0.5)]
a, b, hue, split, fine = pieces(f, col, row, nx, ny, 5, (0, 180)); ledge = split * 1.4; ledge = np.floor(ledge) + step(0.62, 0.95, ledge - np.floor(ledge))
wob = cloud(shape, K, 6, 0.02, 0.002, 1); d = rounded(u, v, px, py, 2.5 * mm) - 1.7 * mm + 0.55 * mm * wob; face = step(-0.4 * mm, 0.6 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (2.5 * mm), 0, 1)) ** 2, 0, 1))
level = 0.42 * a + 0.24 * b + 0.10 * ledge + 0.06 * fine + 0.75 * t[i, 0]
c = ramp(level, [(-2.4, "#2b2a2b"), (-1, "#403f40"), (0, "#565351"), (1, "#6c6763"), (2.4, "#8b837b")], True)
brown = ((r > 0.42) & (r < 0.76)).astype(np.float32); green = (r < 0.18).astype(np.float32); rust = (r > 0.91).astype(np.float32)
c = mix(c, c * np.array([1.06, 0.98, 0.92], np.float32), brown); c = mix(c, c * np.array([0.97, 1.01, 0.995], np.float32), green); c = mix(c, c * np.array([1.16, 1.0, 0.84], np.float32), rust * step(-1.2, 0.8, hue)); c = mix(c, c * np.array([1.06, 0.99, 0.92], np.float32), 0.7 * step(0.7, 1.9, hue))
sand = cloud(shape, K, 9, 0.003, 0.0007, 0.2); g = rgb("#77706a") * (1 + 0.05 * sand + 0.04 * wob)[..., None]
height = 0.0016 * round_ + face * (0.00042 * ledge + 0.00022 * b + 0.00003 * fine + 0.0004 * t[i, 1]) + (1 - face) * 0.0001 * sand; low = hollow(height, K, 0.002); c *= (1 - np.clip(low * 220, 0, 0.35))[..., None]
save("tile-slate-running", mix(g, c, face), relief(height, K, 0.8), face * (0.52 + 0.05 * b + 0.04 * fine) + (1 - face) * 0.9, (S, S), "Split slate wall tile, 0.1545 x 0.07725 pitch, running bond along u, a joint at v 0. Kitchen back splash", texels=1300)
