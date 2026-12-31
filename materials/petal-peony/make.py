"""Draws the petals and leaves of the peony arrangement: four petal colors side by side with fine veins, and a dark green leaf.

    uv run -q --with pillow --with numpy --with scipy materials/petal-peony/make.py"""
import json, pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
M = pathlib.Path(__file__).resolve().parents[1]; H, W = 512, 256
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-6, 1) ** (1 / 2.4) - .055)
v, u = np.mgrid[0:H, 0:W]; v = 1 - (v + .5) / H; u = (u + .5) / W * 2 - 1                                # v: base 0 to tip 1, u: -1 to 1


def petal(base, mid, tip, seed, vein):
    r = np.random.default_rng(seed); n = gaussian_filter(r.normal(size=(H, W)), (60, 5), mode="reflect"); n /= n.std(); b = gaussian_filter(r.normal(size=(H, W)), 40, mode="reflect"); b /= b.std()
    fan = np.sin((u / (.35 + .65 * v)) * 34 + 2 * b) * np.clip(1.1 - v * .5, 0, 1); a, m, t = (lin(c) for c in (base, mid, tip)); k = np.clip(v + .10 * b, 0, 1)[..., None]
    c = np.where(k < .5, a + (m - a) * (k / .5), m + (t - m) * ((k - .5) / .5)); return c * np.exp(vein * (.6 * n + .5 * fan) + .05 * b)[..., None]


C = np.concatenate([petal("#e6dcb4", "#f3ecda", "#f8f3ec", 1, .025), petal("#cc3c4a", "#e96a6c", "#f5a49c", 2, .06), petal("#a01f64", "#c9438a", "#e08bb8", 3, .06), petal("#ebdcaa", "#f3e8c8", "#f8f1e0", 4, .025)], 1)
Image.fromarray((np.clip(srgb(C), 0, 1) * 255 + .5).astype(np.uint8)).save(M / "petal-peony/color.jpg", quality=93)
side = np.abs(u); rib = np.exp(-(u / .035) ** 2); veins = np.maximum(0, np.cos((v * 1.0 - side * .42) * 2 * np.pi * 9)) ** 14 * np.clip(1 - side, 0, 1) ** .3; r = np.random.default_rng(9); b = gaussian_filter(r.normal(size=(H, W)), 26); b /= b.std()
L = lin("#2f4a2b") * np.exp(.12 * b)[..., None]; L = L + (lin("#6d8752") - L) * (np.clip(.55 * rib + .28 * veins, 0, 1))[..., None]; Image.fromarray((np.clip(srgb(L), 0, 1) * 255 + .5).astype(np.uint8)).save(M / "leaf-peony/color.jpg", quality=92)
made = {"source": "drawn by materials/petal-peony/make.py", "license": "made for this project", "color": "#ffffff", "files": {"color": "color.jpg"}}
(M / "petal-peony/material.json").write_text(json.dumps({"id": "petal-peony", **made, "size_m": [.14, .035], "roughness": .62, "translucency": .32}, indent=2) + "\n")
(M / "leaf-peony/material.json").write_text(json.dumps({"id": "leaf-peony", **made, "size_m": [.03, .053], "roughness": .52, "translucency": .15}, indent=2) + "\n")
