"""Stained red oak for the stairs of the second house: treads and risers (wood-oak-umber) handrails (wood-oak-rail), and wall rails (wood-oak-rail-honey). Grain along u.

    uv run -q --with pillow --with numpy --with scipy python materials/wood-oak-umber/make.py

The veneer (Poly Haven, CC0) is in build/floor/ once materials/floor-oak-umber-wide/make.py has run."""
import json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage
ROOT = pathlib.Path(__file__).resolve().parents[2]; lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)
for mid, dark, mid_, light, k, note in (("wood-oak-umber", "321c13", "5d3a2b", "865a43", .30, "Red oak, warm brown stain, satin varnish. Stair treads and risers"), ("wood-oak-rail", "2c170c", "643a21", "8d5a34", .42, "Red oak with open dark pores, brown stain, semi-gloss. Handrails and newels"),
                                    ("wood-oak-rail-honey", "5a3516", "9a6633", "c08a4e", .34, "Red oak, golden stain, semi-gloss. Wall rails of the basement stairs")):
    a = np.asarray(Image.open(ROOT / "build/floor/red_oak_veneer.jpg").convert("L").resize((1024, 1024), Image.LANCZOS), np.float32); a = a - ndimage.gaussian_filter(a, (30, 100), mode="wrap"); g = a / a.std(); g = np.where(g < 0, g * 1.3, g * .65)
    rng = np.random.default_rng(7); b = ndimage.gaussian_filter(rng.normal(0, 1, g.shape).astype(np.float32), (7, 120), mode="wrap"); b /= b.std(); t = np.clip(k * g + .16 * b, -1.7, 1.3)[..., None]
    d, m, l = (lin(np.array(list(bytes.fromhex(c))) / 255) for c in (dark, mid_, light)); c = np.where(t < 0, m * (d / m) ** np.minimum(-t, 1.5), m * (l / m) ** t)
    out = ROOT / "materials" / mid; out.mkdir(exist_ok=True); save = lambda n, x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(out / n, quality=93); save("color.jpg", srgb(c))
    h = -np.clip(-g - .7, 0, 2) * .00003; q = 1024.; dx, dy = np.gradient(h, 1 / q, axis=1), np.gradient(h, 1 / q, axis=0); n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save("normal.jpg", n * .5 + .5)
    save("roughness.jpg", np.repeat((.27 + .06 * np.clip(-g, 0, 2) + .015 * b)[..., None], 3, 2))
    (out / "material.json").write_text(json.dumps({"id": mid, "note": note + ". Made by materials/wood-oak-umber/make.py", "source": "https://polyhaven.com/a/red_oak_veneer", "license": "CC0-1.0", "size_m": [1.0, 1.0], "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
