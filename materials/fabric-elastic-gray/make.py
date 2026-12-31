"""Ribbed elastic band, light gray, ribs along u. uv run -q --with numpy --with pillow materials/fabric-elastic-gray/make.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
D = Path(__file__).parent; N, S = 512, 0.025; rng = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N] / N
rib = 0.5 + 0.5 * np.cos(2 * np.pi * 20 * y); warp = 0.5 + 0.5 * np.cos(2 * np.pi * (28 * x + 0.5 * np.floor(y * 20))); h = rib ** 0.6 * (0.62 + 0.38 * warp); f = np.fft.fft2(rng.normal(size=(N, N))); k = np.hypot(*np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N)); soft = np.real(np.fft.ifft2(f * np.exp(-(k / 60) ** 2))); soft /= np.abs(soft).max()
c = np.clip((0.70 + 0.16 * h + 0.05 * soft)[..., None] * np.array([1, 0.997, 0.985]), 0, 1); Image.fromarray((c * 255).astype("uint8")).save(D / "color.jpg", quality=90)
g = h * 2.2 + soft * 0.4; dx = (np.roll(g, -1, 1) - np.roll(g, 1, 1)); dy = (np.roll(g, 1, 0) - np.roll(g, -1, 0)); n = np.stack([-dx, -dy, np.ones_like(g)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")).save(D / "normal.jpg", quality=92)
(D / "material.json").write_text(json.dumps({"id": "fabric-elastic-gray", "about": "Ribbed elastic band, light gray, ribs along u", "source": "made for this project (make.py)", "license": "Original work", "color": "#c4c4c2", "roughness": 0.9, "normal_strength": 0.6, "sheen": 0.15, "size_m": [S, S], "texels_per_m": int(N / S), "files": {"color": "color.jpg", "normal": "normal.jpg"}}, indent=1) + "\n")
