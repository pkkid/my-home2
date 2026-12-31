"""Turns the fetched oak so that its grain runs along u, halves its size, and writes the material.

    pipeline/fetch_polyhaven.py material wood-oak-brown wood_table_001 2k
    uv run -q --with pillow --with numpy pipeline/fetch_polyhaven.py dye wood-oak-brown "#775237"
    uv run -q --with pillow --with numpy materials/wood-oak-brown/make.py        (once, right after fetching)"""
import json, pathlib
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parent
for k in ("color", "roughness", "normal"):
    im = Image.open(HERE / f"{k}.jpg").convert("RGB").resize((1024, 1024), Image.LANCZOS).rotate(90)          # counterclockwise: the old up now points left
    if k == "normal": a = np.asarray(im); a = np.dstack([255 - a[..., 1], a[..., 0], a[..., 2]]); im = Image.fromarray(a)
    if k == "color": a = np.asarray(im, np.float32); m = a.mean((0, 1)); im = Image.fromarray((m + (a - m) * 0.42).clip(0, 255).astype(np.uint8))      # stained pine is calmer than raw oak
    im.save(HERE / f"{k}.jpg", quality=92)
(HERE / "material.json").write_text(json.dumps({"id": "wood-oak-brown", "source": "https://polyhaven.com/a/wood_table_001, dyed and turned by make.py", "license": "CC0-1.0", "size_m": [0.75, 0.75], "dyed": "#775237", "roughness_range": [0.38, 0.62], "normal_strength": 0.25, "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
