#!/usr/bin/env -S uv run --quiet --python 3.12 --with numpy --with scipy --with opencv-python-headless python
"""Dark stainless of a refrigerator, brushed up and down."""
import pathlib, sys; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "floor-plank-dark"))
from surfacekit import *

N, S = 1024, 0.5; K = N / S; shape = (N, N); a, b = cloud(shape, K, 31, 0.02, 0.0008, 0.25, 160, 90), cloud(shape, K, 32, 0.3, 0.02, 1.2, 12, 90)
c = np.ones((*shape, 3), np.float32) * rgb("#5f5e5e") * (1 + 0.022 * a + 0.012 * b)[..., None]
save("steel-dark-vertical", c, relief(0.0000012 * a, K, 0.4), 0.34 + 0.022 * a + 0.015 * b, (S, S), "Dark stainless steel, brushed along v", metallic=0.9)
