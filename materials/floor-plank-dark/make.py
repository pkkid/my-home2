#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Dark brown wood-look planks, 180 mm wide and about 1.2 m long, along u. Smoky stain that comes and goes along a board, fine dark grain, small bevels."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, ROWS, BOARD = 2048, 16, 0.18; S = ROWS * BOARD; K = N / S; rng = np.random.default_rng(4)
wood = [veneer("oak_veneer_01", 1.83, K, (260, 90)).T, veneer("oak_veneer_05", 1, K, (90, 260)), veneer("silver_oak_veneer_01", 1, K, (90, 260)), veneer("natural_walnut_veneer", 1, K, (120, 300)) * 0.75]
shape = (N, N); smoke = cloud(shape, K, 1, 0.9, 0.03, 1.5, 7); smoke2 = cloud(shape, K, 2, 0.30, 0.008, 1.1, 9); fiber = cloud(shape, K, 3, 0.05, 0.0012, 0.4, 30); wide = cloud(shape, K, 5, 0.5, 0.05, 1.2, 2)
grain, dark, tone, warm, tilt, gloss, edge = (np.zeros(shape, np.float32) for _ in range(7)); before = []; e = [round(i * N / ROWS) for i in range(ROWS + 1)]
for r in range(ROWS):
    while True:                                                                          # end joints stay well apart from those in the row before
        cuts = np.sort(rng.uniform(0, S, rng.integers(2, 4))); gaps = np.diff([*cuts, cuts[0] + S])
        if gaps.min() > 0.75 and gaps.max() < 1.6 and all(abs((a - b + S / 2) % S - S / 2) > 0.2 for a in cuts for b in before): break
    before = cuts; y0, h = e[r], e[r + 1] - e[r]
    for a, length in zip(cuts, gaps):
        x0 = round(a * K); n = round((a + length) * K) - x0; X = (np.arange(n) + x0) % N; W = wood[rng.choice(4, p=[0.4, 0.2, 0.25, 0.15])]; flip = rng.choice((-1, 1)); y, x = np.mgrid[0:h, 0:n].astype(np.float32); at_ = np.ix_(range(y0, y0 + h), X)
        grain[at_] = at(W, y * rng.uniform(0.8, 1.15) + rng.uniform(0, 4000), x * flip + rng.uniform(0, 4000)); oy, ox = rng.uniform(0, N, 2)
        dark[at_] = at(smoke, y + oy, x + ox) * 0.75 + at(smoke2, y + oy, x + ox) * 0.45; tone[at_] = np.clip(rng.normal(0, 0.62), -1.25, 1.25); warm[at_] = rng.normal(0, 1); tilt[at_] = rng.normal(0, 1); gloss[at_] = rng.normal(0, 1)
        edge[at_] = np.minimum(np.minimum(y + 0.5, h - y - 0.5), np.minimum(x + 0.5, n - x - 0.5))
mm = K / 1000; bevel = np.clip(edge / (1.1 * mm), 0, 1); joint = 1 - step(0.15 * mm, 0.75 * mm, edge)
g = np.where(grain < 0, grain * 1.2, grain * 0.75); level = 0.42 * tone + 0.40 * dark + 0.16 * g + 0.09 * fiber
c = ramp(level, [(-2.2, "#201917"), (-1.2, "#2f2521"), (-0.5, "#3f322c"), (0, "#4f3f37"), (0.6, "#624e43"), (1.3, "#775f50"), (2.2, "#8a7060")])
gray = np.dstack([c.mean(2)] * 3); c = mix(c, gray * np.array([1.05, 0.99, 0.94], np.float32), np.clip(0.22 - 0.22 * warm, 0, 0.6)); c = c * (1 - 0.35 * joint[..., None])
pore = np.clip(-g - 0.8, 0, 2.5); height = -0.00042 * (1 - bevel) ** 1.4 - 0.00003 * pore + 0.000012 * fiber + 0.00004 * wide
n = relief(height, K, 0.45); n[..., 1] += tilt * 0.0016; n /= np.linalg.norm(n, axis=2, keepdims=True)
rough = 0.525 + 0.010 * gloss + 0.028 * pore + 0.010 * dark + 0.007 * fiber + 0.12 * joint      # a matte plank with a soft sheen, no sharp glare
save("floor-plank-dark", c, n, rough, (S, S), "Dark brown wood-look planks, 180 mm wide, boards along x, matte. Kitchen, nook, laundry", [f"https://polyhaven.com/a/{w}" for w in ("oak_veneer_01", "oak_veneer_05", "silver_oak_veneer_01", "natural_walnut_veneer")], "CC0-1.0", 720)
