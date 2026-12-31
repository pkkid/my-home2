"""Two antique metals of a bedside lamp and the satin brass of a small tray, 0.12 m squares that repeat: metal-bronze-urn (deep reddish brown, rubbed) and metal-gold-antique (old gold with
brown left in the hollows). Run: uv run -q --with numpy --with pillow --with scipy materials/metal-bronze-urn/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
R = pathlib.Path(__file__).resolve().parents[1]; n = 512; rng = np.random.default_rng(12)
def noise(s): a = gaussian_filter(rng.standard_normal((n, n)), s, mode="wrap"); return a / a.std()
h = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
def make(mid, about, dark, mid_, light, metallic, rough):
    a = .55 * noise((22, 9)) + .45 * noise((7, 5)) + .25 * noise(1.6); t = np.clip(.5 + a * .17, 0, 1)[..., None]; col = np.where(t < .5, h(dark) + (h(mid_) - h(dark)) * t * 2, h(mid_) + (h(light) - h(mid_)) * (t * 2 - 1)); r = np.clip(150 - 60 * (t[..., 0] - .5) * 2 + noise(1) * 6 + noise(12) * 14, 0, 255)
    b = .5 * noise(1.1) + 1.2 * noise(5); gy, gx = np.gradient(np.pad(b * .035, 1, mode="wrap")); N = np.dstack([-gx, gy, np.ones_like(gx)])[1:-1, 1:-1]; N /= np.linalg.norm(N, axis=2, keepdims=True); d = R / mid; d.mkdir(exist_ok=True)
    for k, p in (("color", col), ("roughness", r), ("normal", N * 127.5 + 127.5)): Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)).save(d / f"{k}.jpg", quality=92)
    json.dump({"id": mid, "about": about, "source": "made for this project (materials/metal-bronze-urn/make.py)", "license": "Original work", "color": "#ffffff", "metallic": metallic, "roughness_range": rough, "normal_strength": .6, "size_m": [.12, .12], "files": {k: f"{k}.jpg" for k in ("color", "roughness", "normal")}}, open(d / "material.json", "w"), indent=1)
make("metal-brass-satin", "Satin brass with a soft, uneven shine", "#a08250", "#ab8c57", "#b89a64", .9, [.24, .40]); make("metal-bronze-urn", "Deep reddish brown bronze finish, rubbed", "#1c0f0b", "#341a12", "#54301f", .45, [.16, .42]); make("metal-gold-antique", "Old gold finish with brown in the hollows", "#574024", "#7d5f36", "#a07c48", .6, [.26, .56])
