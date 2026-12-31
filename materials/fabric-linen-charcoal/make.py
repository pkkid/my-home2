"""Cloth, rubber, and slate for the entry, drawn by code: charcoal bench linen, a black herringbone door mat, a clean chalkboard.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-linen-charcoal/make.py"""
import json, math, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]


def noise(r, shape, s): a = nd.gaussian_filter(r.normal(size=shape), s, mode="wrap"); return a / a.std()
def normal(h, k): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def save(mid, spec, color=None, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {}
    if color is not None: Image.fromarray((np.clip(back(color), 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "color.jpg", quality=93); files["color"] = "color.jpg"
    if nrm is not None: Image.fromarray((nrm * 255 + 0.5).astype(np.uint8)).save(out / "normal.jpg", quality=92); files["normal"] = "normal.jpg"
    if rough is not None: Image.fromarray((np.clip(rough, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out / "roughness.jpg", quality=90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": "drawn by materials/fabric-linen-charcoal/make.py", "license": "made for this project", **spec, "files": files}, indent=2) + "\n"); print(mid)


def linen():                                                   # 0.3 m, plain weave with 230 threads each way. Long pale slubs run along u, like on the bench
    r = np.random.default_rng(5); n = 2048; k = 230; y, x = np.mgrid[0:n, 0:n] / n * k; ix, iy = np.floor(x).astype(int), np.floor(y).astype(int); over = (ix + iy) % 2 == 0; fx, fy = x % 1 - 0.5, y % 1 - 0.5
    warp = 0.55 * np.cos(fx * math.pi) + 0.45 * np.where(over, 0, 1) * np.cos(fy * math.pi); weft = 0.55 * np.cos(fy * math.pi) + 0.45 * np.where(over, 1, 0) * np.cos(fx * math.pi); top = weft > warp; h = np.maximum(warp, weft)
    slub = nd.zoom(nd.gaussian_filter(r.normal(size=(k, 256)), (0.35, 9), mode="wrap"), (n / k, n / 256), order=0, mode="nearest"); slub /= slub.std(); slab = nd.zoom(nd.gaussian_filter(r.normal(size=(256, k)), (12, 0.35), mode="wrap"), (n / 256, n / k), order=0, mode="nearest"); slab /= slab.std()
    c = np.where(top[..., None], mix(rgb("#343437"), rgb("#737376"), 0.42 + 0.24 * slub), mix(rgb("#272729"), rgb("#4f4f53"), 0.42 + 0.16 * slab)); c = c * (0.55 + 0.45 * np.clip(h, 0, 1))[..., None] * (1 + 0.03 * noise(r, (n, n), 60) + 0.06 * noise(r, (n, n), 0.8))[..., None]
    save("fabric-linen-charcoal", {"size_m": [0.3, 0.3], "texels_per_m": 6000, "roughness": 0.92, "normal_strength": 0.7, "sheen": 0.12, "sheen_color": "#a9adb5", "sheen_roughness": 0.5}, c, normal(h + 0.12 * np.where(top, slub, slab), 1.6))


def mat():                                                     # 0.2 m, herringbone of ribbed fiber on rubber: strips of 5 cm run along u
    r = np.random.default_rng(6); n = 1024; y, x = np.mgrid[0:n, 0:n] / n * 0.2; strip = np.floor(y / 0.05).astype(int); fy = y % 0.05; t = ((x + np.where(strip % 2 == 0, fy, 0.05 - fy)) / 0.025) % 1; edge = np.minimum(np.abs(t - 0.5) * 2, 1); high = np.clip((0.5 - np.abs(t - 0.5)) * 2 - 0.42, 0, 0.16) / 0.16
    f = noise(r, (n, n), 1.0); g = noise(r, (n, n), 2.4); h = 4.5 * nd.gaussian_filter(high, 2, mode="wrap") + 0.55 * f + 0.4 * g; c = mix(rgb("#121112"), rgb("#2d2b2c"), 0.25 + 0.62 * high) * (1 + 0.16 * f + 0.12 * g)[..., None]
    save("mat-herringbone-black", {"size_m": [0.2, 0.2], "texels_per_m": 3500, "roughness": 0.93}, c, normal(h, 0.55))


def slate():                                                   # a wiped chalkboard: faint clouds of chalk that follow the sponge
    r = np.random.default_rng(8); n = 1024; y, x = np.mgrid[0:n, 0:n]; s = nd.gaussian_filter(r.normal(size=(n, n)), (7, 90), mode="wrap"); s /= s.std(); s = nd.map_coordinates(s, [(y + 40 * np.sin(x / n * 2 * math.pi)) % n, x], order=1, mode="wrap"); cl = noise(r, (n, n), 70); c = mix(rgb("#17191a"), rgb("#4a4d4c"), 0.12 + 0.045 * s + 0.06 * cl + 0.02 * noise(r, (n, n), 1))
    save("chalkboard-black", {"size_m": [0.4, 0.4], "roughness": 0.86}, c, None, 0.84 + 0.03 * s)


linen(); mat(); slate()
