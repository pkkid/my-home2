#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Polished gray granite tile, 0.305 pitch, hairline joints: pale crystals, black mica in drifting clusters and curls."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

from scipy.spatial import cKDTree
N, n, P = 2048, 8, 0.305; S = n * P; K = N / S; mm = K / 1000; shape = (N, N); col, row, u, v, px, py = grid(shape, n, n); i = row * n + col; t = each(n * n, 3, 4); y, x = np.mgrid[0:N, 0:N].astype(np.float32)
def crystals(cell, seed):
    r = np.random.default_rng(seed); m = int((S / cell) ** 2); p = r.random((m, 2)) * N; w = r.random(m); q = np.concatenate([p + (dx * N, dy * N) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]); keep = ((q > -40) & (q < N + 40)).all(1); q, w = q[keep], np.tile(w, 9)[keep]
    j = [cloud(shape, K, seed + s, 0.004, 0.0009, 0.4) * cell * 0.22 * K for s in (1, 2)]; _, a = cKDTree(q).query(np.dstack([x + j[0], y + j[1]]).reshape(-1, 2), workers=8); return w[a].reshape(shape).astype(np.float32)
bend = cloud(shape, K, 21, 0.25, 0.05, 1.8), cloud(shape, K, 22, 0.25, 0.05, 1.8); warp = lambda q: at(q, y + 0.016 * bend[0] * K, x + 0.016 * bend[1] * K)
f = [crystals(0.0034, 30), crystals(0.0021, 40), crystals(0.0060, 50), warp(cloud(shape, K, 1, 0.2, 0.010, 1.2, 4, 15)), warp(cloud(shape, K, 2, 0.1, 0.004, 0.9, 6, 15)), cloud(shape, K, 3, 0.006, 0.0012, 0.4), cloud(shape, K, 4, 0.2, 0.02, 1.4)]
a, b, big, flow, thin, fine, soft = pieces(f, col, row, n, n, 12, (0, 90, 180, 270))
c = ramp(0.45 * a + 0.3 * b + 0.25 * big + 0.05 * soft, [(0.1, "#8f8f8c"), (0.35, "#a8a8a4"), (0.55, "#bdbdb8"), (0.75, "#cbcac4"), (0.95, "#d8d6cf")]); c = mix(c, rgb("#8d8a86"), 0.45 * step(0.80, 0.86, big))
mica = step(0.46, 0.52, 0.62 * b + 0.20 * a + 0.10 * flow + 0.10 * np.exp(-(thin / 0.13) ** 2) * step(0.2, 1.6, flow) + 0.03 * fine - 0.17); c = mix(c, rgb("#2b2b2c") * (1 + 0.15 * fine[..., None]), 0.90 * mica)
d = np.minimum(np.minimum(u, px - u), np.minimum(v, py - v)) - 1.1 * mm; face = step(-0.35 * mm, 0.4 * mm, d); g = rgb("#5f5c57") * (1 + 0.05 * cloud(shape, K, 9, 0.004, 0.001, 0.2))[..., None]
height = 0.0005 * np.clip(d / (0.9 * mm), 0, 1) + 0.000002 * fine * face; no = relief(height, K, 0.5); no[..., :2] += t[i][..., 2:] * 0.0014 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True)
save("granite-hearth", mix(g, c, face), no, face * (0.16 + 0.05 * mica + 0.01 * soft) + (1 - face) * 0.8, (S, S), "Polished gray granite tile with black specks and curls, 0.305 pitch, a joint crossing at uv 0, 0. Hearth in the family room", texels=850, screen_reflections=True)
