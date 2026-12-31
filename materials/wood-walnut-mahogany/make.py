"""Reddish dark walnut for the tables of the great room: wood-walnut-warm (Poly Haven walnut_veneer_02, CC0), stained darker; also a tan hearth stone made from the field stone,
the bare canes of the yucca, and calmer field stone and silver leaf.
uv run -q --with numpy --with scipy --with pillow python materials/wood-walnut-mahogany/make.py"""
import pathlib, json, shutil, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; S = H.parent / "wood-walnut-warm"
a = np.asarray(Image.open(S / "color.jpg").convert("RGB"), float) / 255; a = a * np.array([.74, .60, .60]); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(H / "color.jpg", quality=92)
for f in ("normal.jpg", "roughness.jpg"): shutil.copy(S / f, H / f)
m = json.load(open(S / "material.json")); m.update(id=H.name, source=m["source"] + ", stained by make.py", dyed="#64372a", roughness_range=[.28, .46]); json.dump(m, open(H / "material.json", "w"), indent=2)
C = H.parent / "cane-yucca-tan"; N = 512; r = np.random.default_rng(3); g = lambda s: (lambda q: q / q.std())(gaussian_filter(r.normal(size=(N, N)), s, mode="wrap")); y = np.arange(N)[:, None] + 5 * g((30, 60)); ring = np.exp(-((y % 64 - 8) / 5) ** 2); v = .92 + .07 * g((3, 9)) + .06 * g((40, 6)) - .34 * ring + .10 * np.exp(-((y % 64 - 20) / 6) ** 2)
Image.fromarray(np.clip(np.array([0xbf, 0xa0, 0x66]) * v[..., None], 0, 255).astype(np.uint8)).save(C / "color.jpg", quality=92); json.dump(dict(id=C.name, source="drawn by materials/wood-walnut-mahogany/make.py", license="made for this project", files=dict(color="color.jpg"), size_m=[.18, .18], roughness=.8), open(C / "material.json", "w"), indent=2)
