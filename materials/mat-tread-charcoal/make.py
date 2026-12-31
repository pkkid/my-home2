"""Draws the pile of the stair mats after the owner's photo: short, slightly shaggy loops in one solid color, with thin lines cut into them that
form a lattice of diamonds. The lines are only in the bumps, never in the color. Repeats after three diamonds each way.

    uv run -q --with pillow --with numpy --with scipy materials/mat-tread-charcoal/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
HERE, N, SIZE, COLOR = pathlib.Path(__file__).parent, 2048, (0.450, 0.390), "#4d4842"          # color: measured on the mats in the video against the white risers
DX, DY = SIZE[0] / 3, SIZE[1] / 3; PX, PY = SIZE[0] / N, SIZE[1] / N; rng = np.random.default_rng(7)
lin = lambda h: np.array([(lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)]); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, 1) ** (1 / 2.4) - .055)
noise = lambda s, seed: (lambda a: a / a.std())(gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), s, mode="wrap"))

y, x = np.mgrid[0:N, 0:N]; X, Y = (x + .5) * PX, (y + .5) * PY
h = np.zeros((N, N), np.float32); fiber = np.zeros((N, N), np.float32)
lean = noise(90, 1) * .7                                                                 # neighboring loops lean the same way, as brushed by feet
for k in range(95000):                                                                   # loops: 3 to 6 mm long arcs of yarn, thick as 1.3 mm, tangled
    cx, cy = rng.random(2) * N; a = lean[int(cy), int(cx)] + rng.normal(0, .95) + (np.pi if rng.random() < .3 else 0); L, w, top = rng.uniform(.0015, .0030), rng.uniform(.00050, .00080), rng.uniform(.55, 1.0); turn = rng.normal(0, 190)
    r = int((L + w) / PX) + 2; j, i = np.arange(int(cy) - r, int(cy) + r + 1), np.arange(int(cx) - r, int(cx) + r + 1); u, v = (i[None] - cx) * PX, (j[:, None] - cy) * PY
    s = u * np.cos(a) + v * np.sin(a); t = -u * np.sin(a) + v * np.cos(a) + turn * s * s; q = (s / L) ** 2 * .6 + (t / w) ** 2; z = top * np.sqrt(np.clip(1 - q, 0, 1)) - (.18 * (s / L + 1)) * (q < 1)
    at = np.ix_(j % N, i % N); old = h[at]; new = z > old; old[new] = z[new]; h[at] = old; f = fiber[at]; f[new] = top; fiber[at] = f
# The cut lines. They wander a little and are not equally deep everywhere, because the loops close over them.
wob = lambda seed: .0011 * noise(16, seed) + .0009 * noise(4.5, seed + 50)
def cut(sign, seed):
    p = (X / DX + sign * Y / DY); d = np.abs((p + .5) % 1 - .5) / np.hypot(1 / DX, 1 / DY); d = np.abs(((p + wob(seed) / DX) + .5) % 1 - .5) / np.hypot(1 / DX, 1 / DY)
    return np.exp(-(d / .0011) ** 2) * np.clip(.80 + .30 * noise(45, seed + 9), .25, 1) + .22 * np.exp(-(d / .0042) ** 2)
groove = np.clip(np.maximum(cut(1, 11), cut(-1, 23)), 0, 1)
h = h * (1 - .85 * groove) - .9 * groove
z = gaussian_filter(h, .8, mode="wrap") * .0011; gx, gy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2 / PX, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2 / PY
n = np.dstack([-gx, gy, np.ones_like(z)]); n /= np.linalg.norm(n, axis=2, keepdims=True); Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=90, subsampling=0)
tone = np.exp(.10 * (fiber - fiber.mean()) + .02 * noise(.8, 3)); c = lin(COLOR) * tone[..., None]; c *= lin(COLOR) / c.mean((0, 1)); Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(HERE / "color.jpg", quality=90, subsampling=0)
(HERE / "material.json").write_text(json.dumps({"id": "mat-tread-charcoal", "about": "Pile of the stair mats: short loops in one solid color, cut into diamonds. The cuts are only in the bumps", "source": "drawn by make.py in this folder", "license": "made for this project",
    "files": {"color": "color.jpg", "normal": "normal.jpg"}, "size_m": list(SIZE), "texels_per_m": 4551, "roughness": 0.95, "normal_strength": 1.7, "sheen": 0.08, "sheen_color": "#9a9086", "sheen_roughness": 0.6}, indent=2) + "\n")
# A quick look with light from the side
light = np.array([-.55, .5, .67]); look = np.clip(n @ (light / np.linalg.norm(light)), 0, 1)[..., None] * np.array(Image.fromarray((srgb(c) * 255).astype(np.uint8))) * 2.2
pathlib.Path("build/tmp/n").mkdir(parents=True, exist_ok=True); Image.fromarray(np.clip(look, 0, 255).astype(np.uint8)).save("build/tmp/n/pile.png")
