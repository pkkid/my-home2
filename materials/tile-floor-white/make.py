#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""White glazed 8 in floor tile (0.207 pitch) with dark gray grout, straight grid."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, n, P = 2048, 12, 0.207; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col; t = each(n * n, 2, 4)
wave, soft, speck, fine = pieces([cloud(shape, K, 1, 0.09, 0.02, 1.5), cloud(shape, K, 2, 0.12, 0.012, 1.2), cloud(shape, K, 3, 0.02, 0.0012, 0.5), cloud(shape, K, 4, 0.01, 0.002, 0.6)], col, row, n, n, 5, (0, 90, 180, 270))
wob = cloud(shape, K, 6, 0.05, 0.006, 1); d = rounded(u, v, px, py, 2.5 * mm) - 2.5 * mm + 0.07 * mm * wob; face = step(-0.35 * mm, 0.45 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (2.8 * mm), 0, 1)) ** 2, 0, 1))
c = rgb("#e9e6e0") * (1 + 0.005 * soft + 0.006 * t[i, 0])[..., None]; c = mix(c, c * np.array([1, 0.994, 0.982], np.float32), np.clip(0.4 + 0.4 * t[i, 1], 0, 1)); c *= (1 - 0.05 * step(2.4, 3.4, speck))[..., None]
sand = cloud(shape, K, 9, 0.004, 0.0009, 0.2); g = rgb("#4a4846") * (1 + 0.07 * sand + 0.06 * wob)[..., None]
height = 0.0010 * round_ + face * (0.00007 * wave + 0.000008 * fine) + (1 - face) * 0.00007 * sand; no = relief(height, K, 0.55); no[..., :2] += t[i][..., 2:] * 0.0026 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
rough = face * (0.17 + 0.012 * soft + 0.008 * fine) + (1 - face) * 0.85
save("tile-floor-white", mix(g, c, face), no, rough, (S, S), "White 8 in tile, 0.207 pitch, dark gray grout, a joint crossing at uv 0, 0. Hall bath floor", texels=850, screen_reflections=True)
