"""Colored vinyl for the trim of the two gaming chairs: plain color, with a fine leather grain drawn here. Makes vinyl-blue and vinyl-red.
Run: pipeline/capped.sh 2 uv run -q --with pillow --with numpy --with scipy materials/vinyl-blue/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
R = pathlib.Path(__file__).resolve().parents[1]; n = 1024; size = 0.12; rng = np.random.default_rng(4)
p = rng.random((3400, 2)); q = np.concatenate([p + [a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)]); y, x = np.mgrid[:n, :n] / n
d, _ = cKDTree(q).query(np.stack([x.ravel(), y.ravel()], 1), k=2, workers=2); gap = (d[:, 1] - d[:, 0]).reshape(n, n); h = gaussian_filter(1 - np.exp(-gap / 0.0035), 1.4, mode="wrap") + 0.15 * gaussian_filter(rng.random((n, n)), 1.2, mode="wrap")
gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 1.6, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 1.6; N = np.stack([-gx, gy, np.ones_like(h)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); rough = np.clip(200 - 90 * h / h.max(), 0, 255)
for name, color, words in (("vinyl-blue", "#1c5f97", "Blue"), ("vinyl-red", "#c32a20", "Bright red")):
    f = R / name; f.mkdir(exist_ok=True); Image.fromarray(((N * 0.5 + 0.5) * 255).astype(np.uint8)).save(f / "normal.jpg", quality=92); Image.fromarray(rough.astype(np.uint8)).save(f / "roughness.jpg", quality=90)
    (f / "material.json").write_text(json.dumps({"id": name, "about": f"{words} vinyl with a fine grain, the trim of a gaming chair", "source": "drawn by materials/vinyl-blue/make.py", "license": "made for this project", "color": color, "size_m": [size, size], "roughness_range": [0.36, 0.6], "normal_strength": 0.5, "files": {"normal": "normal.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
