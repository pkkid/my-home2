#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Gray epoxy on a concrete slab with thrown vinyl flakes: white, light gray, and black chips of 2 to 7 mm, thicker in some places than in others."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, S = 2048, 2.4; K = N / S; rng = np.random.default_rng(8); shape = (N, N)
swell = cloud(shape, K, 1, 1.2, 0.12, 1.5); mottle = cloud(shape, K, 2, 0.5, 0.01, 1.2); peel = cloud(shape, K, 3, 0.03, 0.004, 0.8); dens = np.clip(1 + 0.22 * cloud(shape, K, 4, 0.7, 0.1, 1.2), 0.25, 1.9)
c = rgb("#7a7e80") * (1 + 0.012 * mottle + 0.010 * swell)[..., None]; height = 0.00022 * swell + 0.000035 * peel; rough = 0.30 + 0.022 * mottle + 0.012 * peel
UP = 4; kinds = [("#e4e4df", 0.50), ("#b9bcbb", 0.20), ("#1f2021", 0.25), ("#4f5355", 0.05)]
for _ in range(int(S * S * 24000)):
    y, x = rng.integers(0, N, 2)
    if rng.random() > dens[y, x] / 1.9: continue
    r = np.clip(rng.lognormal(0.48, 0.38), 0.7, 3.2) / 1000 * K; n = rng.integers(4, 7); a = np.sort(rng.uniform(0, 2 * np.pi, n)) ; q = r * rng.uniform(0.6, 1.25, n); R = int(r * 1.4) + 2; w = 2 * R + 1
    t = rng.uniform(0, np.pi); p = np.stack([np.cos(a) * q * 1.15, np.sin(a) * q * 0.8], 1) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); big = np.zeros((w * UP, w * UP), np.uint8); cv2.fillPoly(big, [((p + R + 0.5) * UP).astype(np.int32)], 255)
    m = cv2.resize(big, (w, w), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; Y, X = np.ix_((y + np.arange(-R, R + 1)) % N, (x + np.arange(-R, R + 1)) % N)
    h, _ = kinds[rng.choice(4, p=[k[1] for k in kinds])]; col = rgb(h) * rng.uniform(0.88, 1.06); c[Y, X] = mix(c[Y, X], col, m * rng.uniform(0.8, 1)); height[Y, X] += m * rng.uniform(0.00004, 0.00012); rough[Y, X] += m * rng.normal(0, 0.035)
save("floor-garage-flake", c, relief(height, K, 0.7), rough, (S, S), "Gray garage floor coating with white, light gray, and black flakes, satin", texels=850, screen_reflections=True)
