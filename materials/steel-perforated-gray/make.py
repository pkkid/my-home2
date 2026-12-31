"""The front of a computer with small three-cornered holes that get denser toward the bottom.
Run: pipeline/capped.sh 2 uv run -q --with pillow --with numpy --with scipy materials/steel-perforated-gray/make.py"""
import json, pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
R = pathlib.Path(__file__).resolve().parents[1]; rng = np.random.default_rng(8)
def save(name, spec, **pics):
    f = R / name; f.mkdir(exist_ok=True)
    for k, a in pics.items(): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f / f"{k}.jpg", quality=91)
    (f / "material.json").write_text(json.dumps({"id": name, **spec, "license": "made for this project", "source": "drawn by materials/steel-perforated-gray/make.py", "files": {k: f"{k}.jpg" for k in pics}}, indent=2) + "\n")
def bumps(h, s): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s; N = np.stack([-gx, gy, np.ones_like(h)], -1); return (N / np.linalg.norm(N, axis=-1, keepdims=True) * 0.5 + 0.5) * 255
W, H = 1024, 2048; k = 2; im = Image.new("L", (W * k, H * k), 0); d = ImageDraw.Draw(im)      # one picture, 0.19 x 0.38 m
s = W * k / 34
for j in range(int(H * k / (s * 0.87)) + 1):
    for i in range(35):
        for up in (0, 1):
            x, y = (i + 0.5 * (j % 2) + 0.5 * up) * s, j * s * 0.87; t = y / (H * k)
            if t < 0.03 or t > 0.975 or not 0.03 * W * k < x < 0.97 * W * k: continue
            if rng.random() > min(1, max(0, (t - 0.28) / 0.62)) ** 1.3 * 1.05: continue
            r = s * 0.42 * (0.55 + 0.45 * min(1, t * 1.2)); a0 = np.pi / 2 * (1 if up else -1); d.polygon([(x + r * np.cos(a0 + q * 2.0944), y + s * 0.29 + r * np.sin(a0 + q * 2.0944)) for q in range(3)], fill=255)
m = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255; g = gaussian_filter(rng.random((H, W)), 0.7); g = (g - g.mean()) / g.std()
save("steel-perforated-gray", {"about": "Dark gray computer front with three-cornered holes, denser toward the bottom. One picture", "size_m": [0.19, 0.38], "roughness_range": [0.35, 0.95], "normal_strength": 1.0}, color=(np.array((66, 67, 69))[None, None] + g[..., None] * 1.6) * (1 - m[..., None]) + 7 * m[..., None], normal=bumps(-gaussian_filter(m, 1.0), 2.4), roughness=70 + 180 * m + g * 6)
