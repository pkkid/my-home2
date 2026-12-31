"""Woven outdoor fabric of the deck cushions, muted beige. Drawn by code: a plain weave of heathered yarn. Used by web/src/yard/cushions.ts.
    uv run -q --with numpy --with pillow --with scipy materials/fabric-outdoor-beige/make.py"""
import pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
src = (ROOT / "banana-skin/make.py").read_text().split("\nbanana(); cane()")[0]; g = {"__file__": str(ROOT / "banana-skin/make.py")}; exec(compile(src, "kit", "exec"), g)
rgb, mix, noise, normal = g["rgb"], g["mix"], g["noise"], g["normal"]; N, T = 1024, 128; r = np.random.default_rng(8); i = np.arange(N) * T / N; X, Y = np.meshgrid(i, i)
# T threads each way, 2.1 mm wide. Every other crossing one is on top.
fx, fy = X % 1 - 0.5, Y % 1 - 0.5; up = ((X.astype(int) + Y.astype(int)) % 2) == 0
h = np.where(up, np.cos(np.pi * fx) * (0.55 + 0.45 * np.cos(np.pi * fy)), np.cos(np.pi * fy) * (0.55 + 0.45 * np.cos(np.pi * fx)))
warp, weft = noise(r, (N, N), (60, 3)), noise(r, (N, N), (3, 60))
tone = np.where(up, warp, weft)      # yarns differ a little from each other and along their way
c = mix(np.ones((N, N, 3)) * rgb("#a89d8b"), rgb("#c3b9a8"), np.clip(0.5 + 0.28 * tone, 0, 1)); c = c * (0.62 + 0.38 * np.clip(h, 0, 1))[..., None]
g["save"]("fabric-outdoor-beige", {"source": "drawn by materials/fabric-outdoor-beige/make.py", "color": "#ffffff", "about": "Outdoor cushion fabric, muted beige", "size_m": [0.271, 0.271], "roughness_range": [0.85, 1.0], "normal_strength": 0.8, "texels_per_m": 3780, "sheen": 0.06, "sheen_color": "#d8cfc0", "sheen_roughness": 0.6}, c, normal(h, 1.2), 0.94 - 0.05 * h)
