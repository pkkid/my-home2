"""Dark and warm woods of the dining room and nook, from the CC0 walnut scan that wood-walnut-warm uses and the CC0 planks of wood-plank-rustic.

    uv run -q --with pillow --with numpy --with scipy materials/wood-walnut-espresso/make.py
"""
import json, pathlib, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve().parents[1]
to = lambda c: np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4); back = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0.0031308, None) ** (1 / 2.4) - 0.055)
rgb = lambda h: to(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])); mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
load = lambda p: np.asarray(Image.open(p).convert("RGB"), np.float32) / 255
def noise(r, n, s): a = nd.gaussian_filter(r.normal(size=(n, n)), s, mode="wrap"); return a / a.std()
def normal(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * k; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5
WALNUT = "https://polyhaven.com/a/walnut_veneer_02"; PLANK = "https://polyhaven.com/a/raw_wooden_floor_01 and https://polyhaven.com/a/wood_planks"
jpg = lambda a, p, q=93: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(p, quality=q)


def save(mid, src, spec, color, nrm=None, rough=None):
    out = HERE / mid; out.mkdir(exist_ok=True); files = {"color": "color.jpg"}; jpg(back(color), out / "color.jpg")
    if nrm is not None: jpg(nrm, out / "normal.jpg", 92); files["normal"] = "normal.jpg"
    if rough is not None: jpg(rough, out / "roughness.jpg", 90); files["roughness"] = "roughness.jpg"
    (out / "material.json").write_text(json.dumps({"id": mid, "source": f"{src}, stained by materials/wood-walnut-espresso/make.py", "license": "CC0-1.0", **spec, "files": files}, indent=2) + "\n"); print(mid, "#%02x%02x%02x" % tuple((back(color.mean((0, 1))) * 255).astype(int)))


def tones(folder):                                             # the scan as one gray picture, 0 dark grain to 1 light, plus its bumps and gloss
    c = to(load(HERE / folder / "color.jpg")); g = c @ np.array([0.2126, 0.7152, 0.0722]); lo, hi = np.percentile(g, (0.5, 99.5)); return np.clip((g - lo) / (hi - lo), 0, 1), load(HERE / folder / "normal.jpg"), load(HERE / folder / "roughness.jpg")[..., 0]


t, n, r = tones("wood-walnut-warm"); N = t.shape[0]; rnd = np.random.default_rng(5); cloud = noise(rnd, N, 160); fine = noise(rnd, N, 1.0)
def stain(dark, light, power=1.0, cloudy=0.05): return mix(rgb(dark), rgb(light), t ** power * (1 + cloudy * cloud) + 0.02 * fine)
save("wood-walnut-espresso", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.22, 0.42], "normal_strength": 0.3, "texels_per_m": 1200, "screen_reflections": True}, stain("#1b100d", "#5a3d2e", 1.15), n, r)
save("wood-espresso-red", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.22, 0.44], "normal_strength": 0.3, "texels_per_m": 1200}, stain("#22120d", "#40251b", 1.0), n, r)
save("wood-chestnut-dark", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.30, 0.52], "normal_strength": 0.4, "texels_per_m": 1200}, stain("#271911", "#604431", 1.1), n, r)
save("wood-gray-weathered", WALNUT, {"size_m": [0.6, 0.6], "roughness_range": [0.55, 0.80], "normal_strength": 0.6, "texels_per_m": 2000}, stain("#4d463d", "#a79d8d", 0.9), n, r)
save("wood-tan-natural", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.42, 0.60], "normal_strength": 0.4, "texels_per_m": 1500}, stain("#7d5234", "#cf9f74", 0.7), n, r)

# Bar top: nearly black stain that took unevenly, with light streaks along the grain, under a thick clear coat with a faint wave.
def lines(across, along, seed): a = nd.gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), (across, along), mode="wrap"); return a / a.std()
wide = lines(14, 120, 1); hair = lines(1.1, 38, 2); mid = lines(4, 90, 3); bright = np.clip(0.55 * t + 0.32 * wide + 0.20 * mid + 0.16 * hair - 0.42, 0, 1); g = mix(stain("#130b08", "#38221a", 1.3), rgb("#7a4c2c"), bright * 0.27); coat = noise(rnd, N, 26) * 1.6 + noise(rnd, N, 70) * 3.0
save("wood-slab-dark-gloss", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.07, 0.16], "normal_strength": 0.5, "texels_per_m": 1200, "screen_reflections": True}, g, normal(coat, 0.035), np.clip(0.4 + 0.12 * noise(rnd, N, 40) + 0.05 * fine, 0, 1))

# Bar stools: an antique gold-brown stain, rubbed through, with saw marks across the grain.
saw = lines(16, 1.5, 4); rub = noise(rnd, N, 24); hair = lines(1.0, 26, 6); mask = np.clip(noise(rnd, N, 60) * 0.5 + 0.4, 0, 1)
glaze = np.clip(0.62 - 0.62 * t + 0.10 * rub + 0.07 * noise(rnd, N, 7) + 0.09 * hair + 0.16 * np.clip(saw - 0.8, 0, 2) * mask + 0.05 * cloud, 0, 1); bump = -1.0 * np.clip(saw - 0.8, 0, 2) * mask * 3 + 2.4 * rub + 0.5 * hair
save("wood-antique-gold", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.22, 0.46], "normal_strength": 0.6, "texels_per_m": 1500}, mix(rgb("#98774c"), rgb("#3a2919"), glaze), normal(nd.gaussian_filter(bump, 0.8), 0.18), np.clip(0.35 + 0.4 * glaze, 0, 1))
save("wood-antique-dark", WALNUT, {"size_m": [1.0, 1.0], "roughness_range": [0.20, 0.42], "normal_strength": 0.6, "texels_per_m": 1500}, mix(rgb("#64503a"), rgb("#2a1c12"), glaze * 1.15), normal(nd.gaussian_filter(bump, 0.8), 0.18), np.clip(0.35 + 0.4 * glaze, 0, 1))

c = to(load(HERE / "wood-plank-rustic/color.jpg")); g = c @ np.array([0.2126, 0.7152, 0.0722]); own = c / c.mean((0, 1)); g = (g / g.mean())[..., None]; mean = rgb("#4b3527"); nn, rr = load(HERE / "wood-plank-rustic/normal.jpg"), load(HERE / "wood-plank-rustic/roughness.jpg")[..., 0]
save("wood-plank-dark", PLANK, {"size_m": [2.0, 2.0], "roughness_range": [0.34, 0.70], "texels_per_m": 1000}, mean * (own * 0.3 + g * 0.7) ** 1.15, nn, rr)
