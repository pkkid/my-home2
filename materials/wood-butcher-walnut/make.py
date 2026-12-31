"""Walnut butcher block: narrow staves of random length, each cut from another place of a CC0 walnut veneer. Grain along u.

    uv run -q --with pillow --with numpy --with scipy materials/wood-butcher-walnut/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = pathlib.Path(__file__).parent; SRC = HERE.parent / "wood-walnut-warm"; W, H, SU, SV = 2048, 1024, 1.60, .80; ROWS = 18; r = np.random.default_rng(8)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1)); hx = lambda h: lin(np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255)
src = np.asarray(Image.open(SRC / "color.jpg").convert("RGB"), float) / 255; src = lin(src); rough = np.asarray(Image.open(SRC / "roughness.jpg").convert("L"), float) / 255; h0, w0 = src.shape[:2]; mean = src.mean((0, 1)); lum = (src / mean).mean(2)
TONES = [hx(h) for h in ("#5a3c2a", "#6b4730", "#4c3224", "#7a5338", "#623f2b", "#3f2a20", "#8a6044", "#553728")]
col, ro, hi = np.zeros((H, W, 3)), np.zeros((H, W)), np.zeros((H, W)); edges = np.round(np.linspace(0, H, ROWS + 1)).astype(int)
for a, b in zip(edges, edges[1:]):
    cuts = []; x = r.uniform(0, .3)
    while x < SU + .0: cuts.append(x); x += r.uniform(.16, .52)
    if SU - cuts[-1] + cuts[0] < .12: cuts.pop()
    px = [round(c / SU * W) for c in cuts]
    for i, p in enumerate(px):
        q = px[i + 1] if i + 1 < len(px) else px[0] + W; n = q - p; m = b - a; k = w0 / 1.0 * SU / W; y0, x0 = r.integers(0, h0), r.integers(0, w0); flip = r.choice([-1, 1])       # the veneer is 1 m wide
        ys = (y0 + flip * (np.arange(m) * k * .9)).astype(int) % h0; xs = (x0 + np.arange(n) * k).astype(int) % w0; g = lum[np.ix_(ys, xs)]; t = TONES[r.choice(len(TONES), p=[.2, .2, .13, .1, .15, .07, .05, .1])]; warm = src[np.ix_(ys, xs)] / mean
        piece = t * (np.clip(g, .3, 1.6) ** 1.15)[..., None] * (warm / warm.mean(2, keepdims=True)) ** .5 * r.uniform(.92, 1.08); at = np.arange(p, q) % W; col[a:b, at] = piece; ro[a:b, at] = rough[np.ix_(ys, xs)] + r.uniform(-.05, .05); hi[a:b, at] = np.clip(g, .4, 1.5) * .15
        seam = np.ones((m, n)); seam[0] *= .55; seam[:, 0] *= .55; col[a:b, at] *= seam[..., None]; hi[a:b, at] -= (seam < 1) * .5
z = gaussian_filter(hi, .6, mode="wrap") * .00016; gx, gy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2 / (SU / W), (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2 / (SV / H); n = np.dstack([-gx, gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray((srgb(col) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=93, subsampling=0); Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(ro, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=90)
(HERE / "material.json").write_text(json.dumps({"id": "wood-butcher-walnut", "about": "Oiled walnut worktop of 44 mm staves, grain along u", "source": "https://polyhaven.com/a/walnut_veneer_02, cut into staves by materials/wood-butcher-walnut/make.py", "license": "CC0-1.0", "size_m": [SU, SV], "texels_per_m": 1280, "roughness_range": [.30, .50], "normal_strength": .6, "screen_reflections": True, "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
