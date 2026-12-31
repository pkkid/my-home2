"""Things for the small aquarium and the kids' rooms, from pictures this project drew itself: orange fish and dark gravel (recolored), plus a plain screen, orange and taupe plastic,
and light gray linen. Makes fish-orange, gravel-dark, screen-black-plain, fabric-knit-orange, plastic-taupe, fabric-linen-gray, wood-mahogany-satin, paper-cover-navy, -rust, -cream, -teal.
Run: pipeline/capped.sh 2 uv run -q --with pillow --with numpy --with scipy materials/fish-orange/make.py"""
import json, pathlib, shutil
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
R = pathlib.Path(__file__).resolve().parents[1]; ME = "drawn by materials/fish-orange/make.py"
def write(name, spec, pics={}, copies={}):
    f = R / name; f.mkdir(exist_ok=True); files = {}
    for k, a in pics.items(): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f / f"{k}.jpg", quality=91); files[k] = f"{k}.jpg"
    for k, src in copies.items(): shutil.copyfile(R / src, f / f"{k}.jpg"); files[k] = f"{k}.jpg"
    (f / "material.json").write_text(json.dumps({"id": name, "license": "made for this project", "source": ME, **spec, "files": files}, indent=2) + "\n")
load = lambda p: np.asarray(Image.open(R / p).convert("RGB"), float)
def bumps(h, s): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s; N = np.stack([-gx, gy, np.ones_like(h)], -1); return (N / np.linalg.norm(N, axis=-1, keepdims=True) * 0.5 + 0.5) * 255
a = load("fish-silver/color.jpg"); l = a.mean(2, keepdims=True) / 255; w = np.clip(l * 1.25, 0, 1); orange = np.array([236, 104, 24]) * (1 - w) + np.array([255, 196, 120]) * w; dark = np.clip((0.22 - l) / 0.12, 0, 1); spec = json.loads((R / "fish-silver/material.json").read_text())
write("fish-orange", {"about": "Small orange fish, two of them above each other", **{k: v for k, v in spec.items() if k in ("size_m", "roughness", "roughness_range", "metallic", "normal_strength")}}, {"color": orange * (1 - dark) + a * dark}, {k: f"fish-silver/{v}" for k, v in spec["files"].items() if k != "color"})
a = load("gravel-river-tan/color.jpg"); l = a.mean(2, keepdims=True); write("gravel-dark", {"about": "Near black aquarium gravel", "size_m": [0.2, 0.2], "normal_strength": 1.0}, {"color": l * 0.24 + a * 0.05}, {"normal": "gravel-river-tan/normal.jpg", "roughness": "gravel-river-tan/roughness.jpg"})
write("screen-black-plain", {"about": "A screen that is off", "color": "#060607", "roughness": 0.10, "screen_reflections": True})
write("plastic-taupe", {"about": "Rails of the taupe shades", "color": "#8b7e71", "roughness": 0.5})
rng = np.random.default_rng(3); n = 1024
def noise1(axis, coarse, fine): q = rng.random((n // fine, n // coarse) if axis else (n // coarse, n // fine)); big = np.repeat(np.repeat(q, fine, 0), coarse, 1) if axis else np.repeat(np.repeat(q, coarse, 0), fine, 1); return gaussian_filter(big, (fine * 0.45, coarse * 0.45) if axis else (coarse * 0.45, fine * 0.45), mode="wrap")
y, x = np.mgrid[:n, :n]; warp, weft = np.sin(x * 2 * np.pi * 128 / n), np.sin(y * 2 * np.pi * 128 / n); h = 0.5 + 0.25 * warp * np.sign(np.sin(y * np.pi * 128 / n)) + 0.25 * weft * np.sign(np.sin(x * np.pi * 128 / n)); slub = 0.5 * noise1(True, 8, 256) + 0.5 * noise1(False, 256, 8); slub = (slub - slub.mean()) / slub.std(); h = gaussian_filter(h, 0.6, mode="wrap") + 0.10 * slub
write("fabric-linen-gray", {"about": "Gray curtain cloth with a linen look", "size_m": [0.16, 0.16], "roughness": 0.9, "normal_strength": 0.45, "translucency": 0.12, "sheen": 0.15}, {"color": np.array([146, 141, 137])[None, None] * (1 + 0.028 * slub + 0.10 * (h - h.mean()))[..., None], "normal": bumps(h, 0.9)})
k = 24; u, v = x * k / n, y * 36 / n; c = np.abs(np.sin(u * np.pi)); s = (v + 0.35 * np.abs((u % 1) - 0.5) * 2) % 1; h = c ** 0.6 * (0.55 + 0.45 * np.sin(s * np.pi)) + 0.15 * gaussian_filter(rng.random((n, n)), 1, mode="wrap")
write("fabric-knit-orange", {"about": "Orange knitted wool", "size_m": [0.075, 0.075], "roughness": 0.95, "normal_strength": 0.9, "sheen": 0.5}, {"color": np.array([232, 112, 46])[None, None] * (0.72 + 0.30 * h / h.max())[..., None], "normal": bumps(gaussian_filter(h, 1, mode="wrap"), 3)})
a = load("wood-tan-natural/color.jpg"); m = a.mean(); spec = json.loads((R / "wood-tan-natural/material.json").read_text())
for name, dye, why in (("wood-mahogany-satin", (112, 66, 40), "Red-brown mahogany, satin"),): write(name, {"about": why, "size_m": [0.6, 0.6], "normal_strength": 0.3, "roughness_range": [0.26, 0.42], "license": "CC0-1.0", "source": spec["source"] + ", stained by materials/fish-orange/make.py"}, {"color": np.array(dye)[None, None] * (0.45 + 0.55 * a.mean(2, keepdims=True) / m) + (a - a.mean(2, keepdims=True)) * 0.25}, {k: f"wood-tan-natural/{v}" for k, v in spec["files"].items() if k != "color"})
write("plastic-clock-gray", {"about": "Light gray satin plastic", "color": "#a9aaac", "roughness": 0.45}); write("display-clock-gray", {"about": "The front of a small clock in the color of its drum, before its digits are drawn. uv 0 to 1", "color": "#a9aaac", "roughness": 0.45, "size_m": [0.0589, 0.023]})
write("silicone-white", {"about": "Soft white silicone that lets some light through", "color": "#f0eeea", "roughness": 0.5, "translucency": 0.25}); write("plastic-beak-orange", {"about": "Orange silicone", "color": "#ec9a2e", "roughness": 0.45}); write("glaze-panda-black", {"about": "Black glaze", "color": "#141416", "roughness": 0.22}); write("paper-cover-black", {"about": "Black matte paperback cover", "color": "#1a1a1d", "roughness": 0.6})
for q, c, w in (("navy", "#26324a", "Dark blue"), ("rust", "#a3502f", "Rust red"), ("cream", "#ded4bd", "Cream"), ("teal", "#2f6d70", "Teal")): write(f"paper-cover-{q}", {"about": f"{w} book cover, matte", "color": c, "roughness": 0.58})
