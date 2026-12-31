#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Border of two rows of 20 mm dark glass and stone mosaic: near black, a few blue ones, a few with pale stripes. One repeat is 1.28 x 0.04 m."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

W, H, nx, ny, P = 4096, 128, 64, 2, 0.02; K = W / (nx * P); mm = K / 1000; shape = (H, W); y, x = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5; px = P * K; col, row = np.minimum((x / px).astype(int), nx - 1), np.minimum((y / px).astype(int), ny - 1); u, v = x - col * px, y - row * px; i = row * nx + col
rng = np.random.default_rng(14); m = nx * ny; kind = rng.choice(3, m, p=[0.84, 0.08, 0.08]); base = np.array([rgb(h) for h in ("#2b2726", "#353032", "#3d3735", "#252628")])[rng.integers(0, 4, m)]; base[kind == 1] = rgb("#3d4f6e"); base *= rng.uniform(0.85, 1.15, (m, 1)); t = each(m, 3, 4)
soft = cloud(shape, K, 1, 0.012, 0.001, 0.8); c = base[i] * (1 + 0.07 * soft)[..., None]; stripe = (kind[i] == 2) * step(-0.2, 0.5, np.sin((u * 0.96 + v * 0.05) / px * 2 * np.pi * 5 + t[i, 0])); c = mix(c, rgb("#a7a49d"), 0.8 * stripe)
d = rounded(u, v, px, px, 1.2 * mm) - 0.8 * mm; face = step(-0.12 * mm, 0.2 * mm, d); round_ = np.sqrt(np.clip(1 - (1 - np.clip(d / (1.2 * mm), 0, 1)) ** 2, 0, 1)); g = rgb("#9a958d") * (1 + 0.05 * cloud(shape, K, 9, 0.003, 0.0006, 0.2))[..., None]
height = 0.0005 * round_ + 0.00001 * soft * face; no = relief(height, K, 0.6); no[..., :2] += t[i][..., 2:] * 0.012 * face[..., None]; no /= np.linalg.norm(no, axis=2, keepdims=True); rough = face * (0.10 + 0.02 * np.abs(t[i, 1]) + 0.2 * stripe) + (1 - face) * 0.8
f = lambda a: cv2.resize(a.astype(np.float32), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
save("tile-mosaic-dark", f(mix(g, c, face)), f(no), f(rough), (nx * P, ny * P), "Border of two rows of 20 mm dark mosaic. The whole height of the picture is the whole border. Shower of the primary bath", texels=1700)
