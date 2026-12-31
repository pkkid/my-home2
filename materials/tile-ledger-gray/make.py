#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Gray split stone in long thin strips of uneven depth, dry stacked. Weathered like old wood: pale high spots, dark grooves along each strip."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

W, H, Su, Sv = 2048, 1024, 1.6, 0.8; K = W / Su; mm = K / 1000; shape = (H, W); rng = np.random.default_rng(17); y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
hs = rng.uniform(0.026, 0.050, 21); hs = np.round(np.cumsum(hs / hs.sum()) * H).astype(int); tops = [0, *hs]; idx = np.zeros(shape, int); U, V, WW, HH = (np.zeros(shape, np.float32) for _ in range(4)); k = 0
for y0, y1 in zip(tops, tops[1:]):
    while True:
        cuts = np.sort(rng.uniform(0, Su, rng.integers(7, 11))); gaps = np.diff([*cuts, cuts[0] + Su])
        if gaps.min() > 0.07 and gaps.max() < 0.36: break
    for a, L in zip(cuts, gaps):
        for q0, q1 in ([(y0, y1)] if L < 0.12 or rng.random() < 0.62 else [(y0, (m := y0 + int((y1 - y0) * rng.uniform(0.38, 0.62)))), (m, y1)]):      # some strips are two thin ones
            x0 = round(a * K); n = round((a + L) * K) - x0; I = np.ix_(range(q0, q1), (np.arange(n) + x0) % W); idx[I] = k; U[I] = np.arange(n)[None] + 0.5; V[I] = np.arange(q1 - q0)[:, None] + 0.5; WW[I] = n; HH[I] = q1 - q0; k += 1
t = each(k, 3, 8); oy, ox = rng.uniform(0, H, k)[idx], rng.uniform(0, W, k)[idx]; own = lambda q, s=1: at(q, y * s + oy, x + ox)
rough_, split, groove, fine, broad, chip = (own(q) for q in (cloud(shape, K, 1, 0.08, 0.005, 1.4, 2.4), cloud(shape, K, 2, 0.14, 0.009, 1.5, 3.0), cloud(shape, K, 3, 0.09, 0.0022, 1.1, 11), cloud(shape, K, 4, 0.008, 0.001, 0.4), cloud(shape, K, 5, 0.25, 0.03, 1.4, 2), cloud(shape, K, 6, 0.03, 0.003, 0.9)))
ledge = split * 1.6; ledge = np.floor(ledge) + step(0.55, 0.95, ledge - np.floor(ledge))                      # broken faces step down in layers
d = np.minimum(np.minimum(U, WW - U), np.minimum(V, HH - V) * 1.15) + 0.45 * mm * chip; edge = np.clip(d / (4.0 * mm), 0, 1); round_ = np.sqrt(1 - (1 - edge) ** 2); depth = t[idx, 0] * 0.0034 + (V / HH - 0.5) * t[idx, 1] * 0.0022 + (U / WW - 0.5) * t[idx, 2] * 0.0022
height = 0.0048 * round_ + depth + 0.0011 * ledge + 0.00055 * rough_ + 0.00016 * groove + 0.00012 * fine; low = hollow(height, K, 0.004); low2 = hollow(height, K, 0.0015); seam = 1 - step(-0.6 * mm, 1.0 * mm, d)
level = 0.38 * broad + 0.22 * groove + 0.24 * rough_ + 0.22 * ledge + 0.55 * t[idx, 3] + 0.10 * fine
c = ramp(level, [(-2.4, "#4b4844"), (-1.2, "#625e5a"), (-0.3, "#77736e"), (0.6, "#8d8984"), (1.5, "#a5a19b"), (2.5, "#bab6af")], True); c = mix(c, c * np.array([1.015, 0.995, 0.965], np.float32), step(-0.5, 1.5, t[idx, 4] + broad * 0.5)); c *= (1 - np.clip(low * 80, 0, 0.32) - np.clip(low2 * 190, 0, 0.22))[..., None]; c *= (1 - 0.5 * seam)[..., None]
save("tile-ledger-gray", c, relief(height, K, 0.9), 0.78 + 0.03 * fine - 0.02 * rough_ + 0.1 * seam, (Su, Sv), "Gray split-face ledger stone, long thin strips of uneven depth, dry stacked, strips along u. Laundry", texels=1200)
