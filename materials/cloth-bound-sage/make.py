"""Cloth of hardcover books in four colors (cloth-bound-*), and the plaited strips of a basket (strip-charcoal, strip-gray).
Run: uv run -q --with numpy --with pillow --with scipy materials/cloth-bound-sage/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
R = pathlib.Path(__file__).resolve().parents[1]; n = 512; y, x = np.mgrid[0:n, 0:n] / n; hexc = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
def nz(s, rng): a = gaussian_filter(rng.standard_normal((n, n)), s, mode="wrap"); return a / a.std()
def write(mid, about, h, col, spec, bump):
    gy, gx = np.gradient(np.pad(h * bump, 1, mode="wrap")); N = np.dstack([-gx, gy, np.ones_like(gx)])[1:-1, 1:-1]; N /= np.linalg.norm(N, axis=2, keepdims=True); d = R / mid; d.mkdir(exist_ok=True)
    for k, a in (("color", col), ("normal", N * 127.5 + 127.5)): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(d / f"{k}.jpg", quality=91)
    json.dump({"id": mid, "about": about, "source": "made for this project (materials/cloth-bound-sage/make.py)", "license": "Original work", "color": "#ffffff", **spec, "files": {"color": "color.jpg", "normal": "normal.jpg"}}, open(d / "material.json", "w"), indent=1)
rng = np.random.default_rng(3); a, b = np.cos(2 * np.pi * 64 * x + .4 * nz((20, 1), rng)), np.cos(2 * np.pi * 64 * y + .4 * nz((1, 20), rng)); over = np.sign(np.cos(2 * np.pi * 32 * x) * np.cos(2 * np.pi * 32 * y)); h = np.where(over > 0, .5 + .5 * a, .5 + .5 * b); h = gaussian_filter(h, .7, mode="wrap") + .10 * nz((14, 1), rng) + .10 * nz((1, 14), rng)
for name, c in (("sage", "#76816f"), ("rust", "#83452f"), ("cream", "#c7bba2"), ("ink", "#2c3a4a")): write(f"cloth-bound-{name}", f"Woven cloth of a hardcover book, {name}", h, hexc(c)[None, None] * (.93 + .14 * h + .02 * nz(20, rng))[..., None], {"roughness": .86, "normal_strength": .45, "size_m": [.04, .04], "texels_per_m": 12800}, .8)
f = .6 * nz((1, 60), rng) + .4 * nz((2.5, 90), rng); 
for name, c in (("charcoal", "#33353a"), ("gray", "#74777b")): write(f"strip-{name}", f"Flat strip of a plaited basket, {name}, fibers along u", f, hexc(c)[None, None] * (1 + .09 * f + .03 * nz(18, rng))[..., None], {"roughness": .62, "normal_strength": .5, "size_m": [.08, .08], "texels_per_m": 6400}, .35)
