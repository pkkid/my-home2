"""Cream upholstery leather: the grain of materials/leather-black (drawn for this project), larger, with soft clouds of color. Repeats after 0.5 m.
uv run -q --with numpy --with scipy --with pillow materials/leather-cream-warm/make.py"""
import pathlib, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; S = H.parent / "leather-black"; N = 2048; tile = lambda f: np.tile(np.asarray(Image.open(S / f).convert("RGB").resize((N // 2, N // 2), Image.LANCZOS)), (2, 2, 1))
def cloud(s, k): a = gaussian_filter(np.random.default_rng(k).normal(size=(N, N)), s, mode="wrap"); return a / a.std()
Image.fromarray(tile("normal.jpg")).save(H / "normal.jpg", quality=93); g = tile("color.jpg").astype(float).mean(2); g /= g.mean(); base = np.array([0xbf, 0xa2, 0x82]); v = 1 + .10 * (g - 1) + .016 * cloud(120, 1) + .008 * cloud(30, 2); c = base * v[..., None] * (1 + .012 * cloud(160, 3)[..., None] * np.array([0, -.4, -1.4]))
Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(H / "color.jpg", quality=93); Image.fromarray(np.clip(tile("roughness.jpg").astype(float).mean(2) + 14 * cloud(70, 5), 0, 255).astype(np.uint8)).save(H / "roughness.jpg", quality=90)
json.dump(dict(id="leather-cream-warm", source="made for this project (make.py), grain from leather-black", license="made for this project", files=dict(color="color.jpg", normal="normal.jpg", roughness="roughness.jpg"), size_m=[.44, .44], roughness_range=[.34, .62], normal_strength=.5, texels_per_m=4600), open(H / "material.json", "w"), indent=2)
