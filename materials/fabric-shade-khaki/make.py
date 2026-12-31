"""Khaki gold faille of a lampshade: a fine cloth with soft ribs across. Run: uv run -q --with numpy --with pillow --with scipy materials/fabric-shade-khaki/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
D = pathlib.Path(__file__).resolve().parent; n = 512; rng = np.random.default_rng(4); y, x = np.mgrid[0:n, 0:n] / n; S = .06
nz = lambda s: (lambda a: a / a.std())(gaussian_filter(rng.standard_normal((n, n)), s, mode="wrap"))
rib = np.cos(2 * np.pi * 80 * y + .5 * nz((3, 60))) * .5 + .5; warp = np.cos(2 * np.pi * 128 * x) * .5 + .5; h = rib * .7 + warp * rib * .3 + nz((1.2, 26)) * .10
col = np.array((160, 141, 108))[None, None] * (1 + .03 * (h - h.mean()) + .014 * nz((1.5, 40)) + .012 * nz(30))[..., None]
gy, gx = np.gradient(np.pad(h * .25, 1, mode="wrap")); N = np.dstack([-gx, gy, np.ones_like(gx)])[1:-1, 1:-1]; N /= np.linalg.norm(N, axis=2, keepdims=True)
for k, a in (("color", col), ("normal", N * 127.5 + 127.5)): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(D / f"{k}.jpg", quality=91)
json.dump({"id": "fabric-shade-khaki", "about": "Khaki gold ribbed cloth of a lampshade", "source": "made for this project (materials/fabric-shade-khaki/make.py)", "license": "Original work", "color": "#ffffff", "roughness": .72, "translucency": .5, "normal_strength": .4, "sheen": .12, "size_m": [S, S], "texels_per_m": 8533, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, open(D / "material.json", "w"), indent=1)
