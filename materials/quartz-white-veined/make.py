#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Polished white quartz with a few soft gray veins that wander and fade, and a very faint cloud."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, S = 2048, 2.4; K = N / S; shape = (N, N); a, b, m, n, s = cloud(shape, K, 21, 1.6, 0.05, 2.6, 2.6, 32), cloud(shape, K, 22, 0.35, 0.01, 1.7), cloud(shape, K, 23, 0.6, 0.12, 1.6), cloud(shape, K, 24, 0.5, 0.02, 1.8, 2.2, -28), cloud(shape, K, 25, 0.004, 0.0012, 0.2)
w = a + 0.05 * b; q = n + 0.08 * b; vein = np.exp(-(w / 0.010) ** 2) * step(-0.1, 1.3, m) + 0.45 * np.exp(-(w / 0.07) ** 2) * step(0, 1.6, m) + 0.5 * np.exp(-((q - 0.4) / 0.010) ** 2) * step(0.2, 1.6, -m)
c = np.ones((*shape, 3), np.float32) * rgb("#e6e4df"); c *= (1 + 0.007 * b + 0.004 * s)[..., None]; c = mix(c, rgb("#a9a39b") * np.ones_like(c), np.clip(0.55 * vein, 0, 0.6))
no = np.zeros((*shape, 3), np.float32); no[..., 2] = 1
save("quartz-white-veined", c, no, 0.17 + 0.02 * b + 0.03 * vein, (S, S), "White quartz with soft gray veins. Kitchen counters and island", texels=850)
