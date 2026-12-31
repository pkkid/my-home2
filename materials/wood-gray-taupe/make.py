"""Stains the CC0 veneer of materials/wood-gray-weathered for two picture frames: wood-gray-taupe (nook prints) and wood-brown-umber (world map).
Run: uv run --with numpy --with pillow materials/wood-gray-taupe/make.py"""
import json, pathlib, shutil
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]; SRC = ROOT / "wood-gray-weathered"; base = json.loads((SRC / "material.json").read_text())
a = np.asarray(Image.open(SRC / "color.jpg").convert("RGB")).astype(float) / 255; g = a @ np.array([0.3, 0.5, 0.2]); g = g / g.mean()
for mid, color, contrast, rough in (("wood-gray-taupe", (0x7f, 0x74, 0x6f), 0.55, [0.55, 0.78]), ("wood-brown-umber", (0x5d, 0x47, 0x3a), 0.75, [0.5, 0.74])):
    d = ROOT / mid; d.mkdir(exist_ok=True); c = np.array(color) / 255 * (1 + (g[..., None] - 1) * contrast); Image.fromarray((np.clip(c, 0.015, 0.93) * 255 + 0.5).astype(np.uint8)).save(d / "color.jpg", quality=93)
    for k in ("normal", "roughness"): shutil.copyfile(SRC / f"{k}.jpg", d / f"{k}.jpg")
    (d / "material.json").write_text(json.dumps({"id": mid, "source": "https://polyhaven.com/a/walnut_veneer_02, stained by materials/wood-gray-taupe/make.py", "license": "CC0-1.0", "color": "#ffffff", "metallic": 0, "size_m": base["size_m"], "roughness_range": rough, "normal_strength": base["normal_strength"], "texels_per_m": base["texels_per_m"], "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
