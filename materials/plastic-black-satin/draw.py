"""Draws the roughness pictures of the plain plastics, metals, and lacquer: the slight unevenness that keeps a clean surface from looking computer-made.
uv run -q --with numpy --with scipy --with pillow materials/plastic-black-satin/draw.py"""
import json, pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
ROOT = pathlib.Path(__file__).resolve().parent.parent

def cloud(n, sx, sy, seed):
    a = gaussian_filter(np.random.default_rng(seed).standard_normal((n, n)), (n * sy, n * sx), mode="wrap"); return a / (3 * a.std())

def make(mid, color, lo, hi, size, kind="smooth", n=512, seed=1, grain=0.0, **more):
    if kind == "smooth": v = 0.62 * cloud(n, .09, .09, seed) + 0.38 * cloud(n, .022, .022, seed + 1)       # hands and polishing cloths
    if kind == "brushed": v = 0.7 * cloud(n, .12, .0016, seed) + 0.4 * cloud(n, .08, .08, seed + 1)        # drawn metal, lines along u
    if kind == "grain": v = 0.80 * cloud(n, .0024, .0024, seed) + 0.16 * cloud(n, .07, .07, seed + 1)      # molded plastic with a fine texture
    d = ROOT / mid; d.mkdir(exist_ok=True); files = {"roughness": "roughness.jpg"}
    Image.fromarray(np.clip((v * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)).convert("RGB").save(d / "roughness.jpg", quality=90)
    if grain:
        h = gaussian_filter(np.random.default_rng(seed + 5).standard_normal((n, n)), 1.3, mode="wrap"); h *= grain / h.std(); dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2
        nn = np.stack([-dx, -dy, np.ones_like(dx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); files["normal"] = "normal.jpg"
        Image.fromarray(((nn * .5 + .5) * 255).round().astype(np.uint8)).save(d / "normal.jpg", quality=94)
    (d / "material.json").write_text(json.dumps({"id": mid, "source": "made for this project (materials/plastic-black-satin/draw.py)", "license": "made for this project", "color": color, "roughness": round((lo + hi) / 2, 3),
        "roughness_range": [lo, hi], "files": files, "size_m": [size, size], **more}, indent=2) + "\n")

make("lacquer-black-gloss", "#070708", 0.035, 0.085, 0.7, seed=11, texels_per_m=400)
make("plastic-black-satin", "#121213", 0.30, 0.46, 0.25, seed=21, texels_per_m=1200)
make("plastic-ivory-gloss", "#e6e2d6", 0.16, 0.30, 0.25, seed=31, texels_per_m=1200)
make("plastic-charcoal-shell", "#17181a", 0.27, 0.39, 0.10, "grain", seed=41, grain=0.10, texels_per_m=3000)
make("plastic-silver-gray", "#7a7e81", 0.24, 0.38, 0.25, seed=51, metallic=0.35, texels_per_m=1200)
make("metal-aluminum-satin", "#c3c5c7", 0.27, 0.40, 0.12, "brushed", seed=61, metallic=1.0, texels_per_m=2500)
make("metal-chrome-polished", "#d5d7d9", 0.03, 0.12, 0.25, seed=71, metallic=1.0, texels_per_m=1000)
make("metal-brass-polished", "#d6b981", 0.16, 0.34, 0.20, seed=81, metallic=1.0, texels_per_m=1200)
make("screen-black-gloss", "#050506", 0.05, 0.075, 0.9, seed=91, texels_per_m=300)
