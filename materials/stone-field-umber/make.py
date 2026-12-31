"""Rough field stone in browns, tans, and grays that change over about 25 cm, so every stone of a wall takes its own color from another place. Repeats after 1.6 m.
uv run -q --with numpy --with scipy --with pillow materials/stone-field-umber/make.py"""
import pathlib, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; N, SIZE = 2048, 1.6
def noise(s, k): a = gaussian_filter(np.random.default_rng(k).normal(size=(N, N)), s, mode="wrap"); return a / a.std()
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float); pal = [rgb(c) for c in ("#705c49", "#846a50", "#62564b", "#786654", "#8c6f50", "#6c5e50")]
w = np.stack([noise(95, 10 + i) for i in range(6)]); w = np.exp(2.1 * w); w /= w.sum(0); c = sum(p[None, None] * q[..., None] for p, q in zip(pal, w)); z = .5 * noise(14, 1) + .45 * noise(5, 2) + .4 * noise(1.6, 3) + .25 * noise(.7, 4); vein = np.exp(-(noise((6, 40), 5) / .12) ** 2); v = 1 + .07 * noise(22, 6) + .06 * noise(3, 7) + .05 * z - .05 * vein
Image.fromarray(np.clip(c * v[..., None], 0, 255).astype(np.uint8)).save(H / "color.jpg", quality=91); h = gaussian_filter(z, .7, mode="wrap") * .0011; e = SIZE / N; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / e, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / e; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(H / "normal.jpg", quality=90); json.dump(dict(id="stone-field-umber", source="made for this project (make.py)", license="made for this project", files=dict(color="color.jpg", normal="normal.jpg"), size_m=[SIZE, SIZE], roughness=.88, normal_strength=1.0, texels_per_m=1280), open(H / "material.json", "w"), indent=2)

T = H.parent / "stone-hearth-tan"; T.mkdir(exist_ok=True); v = 1 + .035 * noise(60, 21) + .03 * noise(6, 22) + .035 * noise(1.2, 23); c = rgb("#94836c")[None, None] * v[..., None]      # sawn sandstone for the hearth
Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(T / "color.jpg", quality=91); Image.open(H / "normal.jpg").save(T / "normal.jpg", quality=90); json.dump(dict(id="stone-hearth-tan", source="made for this project (stone-field-umber/make.py)", license="made for this project", files=dict(color="color.jpg", normal="normal.jpg"), size_m=[SIZE, SIZE], roughness=.8, normal_strength=.45, texels_per_m=1280), open(T / "material.json", "w"), indent=2)
