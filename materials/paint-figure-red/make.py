"""The paint of the three frogs on the piano: one color each, thin and worn on edges, a little dull in the low spots. And the red ball that has lost much of its paint.

    uv run -q --with pillow --with numpy --with scipy materials/paint-figure-red/make.py
"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parents[1]; g = np.random.default_rng(5); hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
def noise(s, n=512): a = gaussian_filter(g.standard_normal((n, n)), s, mode="wrap"); return a / a.std()
def save(id, a, rough, size, note): d = ROOT / id; d.mkdir(exist_ok=True); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(d / "color.jpg", quality=92); Image.fromarray(np.clip(rough * 255, 0, 255).astype(np.uint8)).save(d / "roughness.jpg", quality=90); (d / "material.json").write_text(json.dumps({"id": id, "source": "drawn by materials/paint-figure-red/make.py", "license": "made for this project", "size_m": size, "roughness": round(float(rough.mean()), 2), "roughness_range": [round(float(rough.min()), 2), round(float(rough.max()), 2)], "note": note, "files": {"color": "color.jpg", "roughness": "roughness.jpg"}}, indent=2) + "\n")
def over(a, c, m): return a * (1 - m[..., None]) + hexa(c) * m[..., None]
soft = lambda x, lo, hi: np.clip((x - lo) / (hi - lo), 0, 1)
for id, base, dark, light in (("paint-figure-red", "#7d1520", "#4a0b12", "#9c3a35"), ("paint-figure-green", "#4a6340", "#26331f", "#718a5e"), ("paint-figure-black", "#17181a", "#0b0b0d", "#2c2d33")):
    a = np.ones((512, 512, 3)) * hexa(base); m = noise(14); a = over(a, dark, 0.35 * soft(m + 0.8 * noise(3), 0.2, 2.6)); a = over(a, light, 0.30 * soft(noise(4) + 0.8 * noise(1.5), 0.9, 2.6)); a *= 1 + 0.03 * noise(1)[..., None]; save(id, a, np.clip(0.40 + 0.07 * noise(8) + 0.03 * noise(2), 0.24, 0.62), [0.08, 0.08], "Brushed on by hand")
v = np.linspace(0, 1, 512)[:, None]; u = np.linspace(0, 1, 512)[None]; front = np.exp(-((u - 0.55) / 0.24) ** 2) * np.exp(-((v - 0.60) / 0.26) ** 2)      # v runs from the top of the picture, the ball's top
worn = soft(front * 3.4 + 0.45 * noise(9) + 0.35 * noise(2.5) - 1.15, 0, 0.35); a = np.ones((512, 512, 3)) * hexa("#7a1a22"); a = over(a, "#4c0d13", 0.5 * soft(noise(12), 0.5, 1.8)); a = over(a, "#b7a89a", soft(worn * 1.0 - 0.0, 0, 0.6) * (worn < 0.75)); y = np.ones_like(a) * hexa("#ad9b45") * (1 + 0.05 * noise(10)[..., None]); q = soft(worn, 0.55, 0.95)[..., None]; a = a * (1 - q) + y * q; a = over(a, "#7a1a22", 0.9 * soft(noise(2.2), 1.7, 2.1))
save("paint-figure-ball", a, np.clip(0.42 + 0.06 * noise(5), 0.28, 0.6), [1, 1], "Once around the ball. The red has rubbed off to yellow on one side")
