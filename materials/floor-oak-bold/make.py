#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Orange-brown oak strips, 77 mm wide, with bold arched grain, satin. Boards along u. For the family room."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, ROWS, BOARD = 2048, 36, 0.077; S = ROWS * BOARD; K = N / S; rng = np.random.default_rng(6); shape = (N, N); mm = K / 1000
def arches(seed):
    """Flat-sawn oak: growth rings cut as long nested arches. The rings are level lines of a slowly bending trunk."""
    r = np.random.default_rng(seed); h, n = round(BOARD * K) + 2, round(1.3 * K); y, x = np.mgrid[0:h, 0:n].astype(np.float32); y = y / K - BOARD / 2 - r.uniform(-0.03, 0.03); x = x / K
    bend = sum(r.normal(0, 1) * w * np.sin(2 * np.pi * x / l + r.uniform(0, 6.3)) for w, l in ((0.011, 1.1), (0.0045, 0.42), (0.0016, 0.17))); y = y - bend * 0.35
    lean = r.uniform(0.035, 0.09) * r.choice((-1, 1)); c = lean * x + sum(r.normal(0, 1) * w * np.sin(2 * np.pi * x / l + r.uniform(0, 6.3)) for w, l in ((0.010, 0.9), (0.004, 0.33))); rad = np.sqrt(y ** 2 * r.uniform(0.7, 1.6) + 0.0002) + c
    ring = (rad + 0.0008 * at(wob, y * K + r.uniform(0, 999), x * K + r.uniform(0, 999))) / r.uniform(0.0055, 0.0085); q = ring - np.floor(ring); return np.exp(-((q - 0.55) / 0.17) ** 2) + 0.6 * np.clip(q, 0, 0.55)
wob = cloud(shape, K, 1, 0.05, 0.003, 1.0, 4); pores = cloud(shape, K, 2, 0.02, 0.0007, 0.35, 16); fiber = cloud(shape, K, 3, 0.05, 0.0014, 0.6, 30); smoke = cloud(shape, K, 4, 0.5, 0.03, 1.4, 5)
level, dark, tilt, gloss, edge = (np.zeros(shape, np.float32) for _ in range(5)); before = []; e = [round(i * N / ROWS) for i in range(ROWS + 1)]; k = 0
for r in range(ROWS):
    while True:
        cuts = np.sort(rng.uniform(0, S, rng.integers(4, 7))); gaps = np.diff([*cuts, cuts[0] + S])
        if gaps.min() > 0.3 and gaps.max() < 1.2 and all(abs((a - b + S / 2) % S - S / 2) > 0.12 for a in cuts for b in before): break
    before = cuts; y0, h = e[r], e[r + 1] - e[r]
    for a, length in zip(cuts, gaps):
        x0 = round(a * K); n = round((a + length) * K) - x0; I = np.ix_(range(y0, y0 + h), (np.arange(n) + x0) % N); k += 1; g = arches(k)[:h, :n][:, ::rng.choice((-1, 1))]; oy, ox = rng.uniform(0, N, 2); y, x = np.mgrid[0:h, 0:n].astype(np.float32)
        p = at(pores, y + oy, x + ox); dark[I] = g * (0.55 + 0.45 * step(-0.7, 0.9, p)) * rng.uniform(0.7, 1.1); level[I] = np.clip(rng.normal(0, 0.42), -0.8, 0.8) + 0.30 * at(smoke, y + oy, x + ox) + 0.12 * at(fiber, y + oy, x + ox); tilt[I] = rng.normal(0, 1); gloss[I] = rng.normal(0, 1)
        edge[I] = np.minimum(np.minimum(y + 0.5, h - y - 0.5), np.minimum(x + 0.5, n - x - 0.5))
joint = 1 - step(0.1 * mm, 0.7 * mm, edge); c = ramp(0.72 * level - 1.15 * (dark - 0.40), [(-2.2, "#73431f"), (-1.1, "#8a5632"), (0, "#a9744a"), (0.9, "#ba875f"), (1.8, "#c89a73")], True); c *= (1 - 0.38 * joint)[..., None]
height = -0.0002 * joint - 0.000035 * np.clip(dark - 0.5, 0, 1); n = relief(height, K, 0.45); n[..., 1] += tilt * 0.0014; n /= np.linalg.norm(n, axis=2, keepdims=True)
save("floor-oak-bold", c, n, 0.30 + 0.015 * gloss + 0.05 * dark + 0.25 * joint, (S, S), "Orange-brown oak strip, 77 mm, bold arched grain, boards along x, satin. Family room", texels=740, screen_reflections=True)
