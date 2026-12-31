#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Dark slate-look 12 in tile (0.312 pitch): cloudy brown-gray glaze over a softly uneven face, light grout."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, n, P = 2048, 8, 0.312; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col; t = each(n * n, 3, 4)
f = [cloud(shape, K, 1, 0.22, 0.012, 1.7, 1.3, 35), cloud(shape, K, 2, 0.09, 0.004, 1.25, 1.25, 35), cloud(shape, K, 3, 0.3, 0.03, 1.4), cloud(shape, K, 4, 0.08, 0.014, 1.5, 1.5, 35), cloud(shape, K, 5, 0.02, 0.0015, 0.6), cloud(shape, K, 7, 0.10, 0.004, 1.1, 2.2, 35)]
a, b, hue, swell, fine, cleft = pieces(f, col, row, n, n, 5, (0, 90, 180, 270)); ridge = np.exp(-(cleft / 0.05) ** 2) * step(0.2, 1.4, b)      # thin edges where layers of slate end
wob = cloud(shape, K, 6, 0.05, 0.006, 1); d = rounded(u, v, px, py, 4 * mm) - 2.1 * mm + 0.3 * mm * wob; face = step(-0.3 * mm, 0.5 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (3 * mm), 0, 1)) ** 2, 0, 1))
level = 0.50 * a + 0.24 * b + 0.05 * fine + 0.20 * t[i, 0]
c = ramp(level, [(-2.2, "#35322f"), (-1, "#454040"), (0, "#575354"), (1, "#6d6866"), (2.2, "#85817f")], True); c = mix(c, c * np.array([1.035, 0.985, 0.95], np.float32), step(-0.3, 1.7, hue)); c = mix(c, c * np.array([0.985, 0.995, 1.015], np.float32), step(0, 1.7, -hue)); c *= (1 - 0.14 * ridge)[..., None]
sand = cloud(shape, K, 9, 0.004, 0.0009, 0.2); g = rgb("#a29c95") * (1 + 0.04 * sand + 0.05 * wob)[..., None]
height = 0.0009 * round_ + face * (0.00020 * swell + 0.000015 * b - 0.00004 * ridge + 0.000004 * fine) + (1 - face) * 0.00007 * sand; no = relief(height, K, 0.8); no[..., :2] += t[i][..., 2:] * 0.002 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
rough = face * (0.31 + 0.03 * b + 0.02 * fine) + (1 - face) * 0.88
save("tile-floor-slate", mix(g, c, face), no, rough, (S, S), "Dark slate-look tile, 0.312 pitch, light grout, a joint crossing at uv 0, 0. Primary bath floor", texels=820, screen_reflections=True)
