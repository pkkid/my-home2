"""Paints one short, bare fingernail: pink bed, pale half moon at the root, thin off-white edge, faint lengthwise ridges. v runs from the root to the free edge.

    uv run -q --with numpy --with pillow --with scipy materials/nail-hand/make.py"""
import json, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE, N = pathlib.Path(__file__).resolve().parent, 512; step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda h: (lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))(np.array([int(h[k:k + 2], 16) for k in (1, 3, 5)]) / 255); srgb = lambda a: (lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055))(np.clip(a, 0, 1))
noise = lambda s, k: (lambda a: a / a.std())(gaussian_filter(np.random.default_rng(k).normal(size=(N, N)), s, mode="nearest"))
u, v = np.meshgrid((np.arange(N) + .5) / N * 2 - 1, 1 - (np.arange(N) + .5) / N); mix = lambda c, to, k: c + (to - c) * np.clip(k, 0, 1)[..., None]
c = np.ones((N, N, 3)) * lin("#d29c8a"); c = mix(c, lin("#c98975"), 0.35 * step(0.45, 0.85, v) + 0.10 * noise(60, 1)); c = mix(c, lin("#dcb3a4"), 0.35 * np.exp(-(u / 0.45) ** 2) * step(0.2, 0.5, v) * (1 - step(0.6, 0.85, v)))
moon = 0.245 - 0.20 * (u / 0.62) ** 2 + 0.008 * noise(20, 2); c = mix(c, lin("#e2c3b6"), 0.62 * (1 - step(-0.03, 0.035, v - moon)))
edge = 0.925 - 0.13 * np.abs(u) ** 2.4 + 0.004 * noise(12, 3); c = mix(c, lin("#b86f5c"), 0.45 * np.exp(-((v - edge + 0.028) / 0.018) ** 2)); c = mix(c, lin("#e3d3c2"), 0.86 * step(-0.008, 0.012, v - edge)); c = mix(c, lin("#b67663"), 0.42 * step(0.80, 1.0, np.abs(u)) + 0.4 * (1 - step(0.02, 0.09, v - 0.10 * np.abs(u) ** 3)))
ridge = gaussian_filter(np.random.default_rng(4).normal(size=(1, N)), (0, 5), mode="nearest"); ridge = np.repeat(ridge / ridge.std(), N, 0); c = c * np.exp(0.018 * ridge + 0.012 * noise(9, 5))[..., None]
h = 0.0045 * ridge + 0.004 * noise(26, 6) + 0.0012 * noise(2, 7); px = 11 / N; gx, gy = np.gradient(h, axis=1) / px, np.gradient(h, axis=0) / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); r = np.clip(0.33 + 0.03 * noise(14, 8) + 0.02 * noise(3, 9) + 0.14 * step(0.86, 1, np.abs(u)) + 0.1 * (1 - step(0.03, 0.12, v)), 0.25, 0.6)
Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=93, subsampling=0); Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=93, subsampling=0); Image.fromarray((r * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=90)
json.dump({"id": "nail-hand", "about": "One fingernail, texture coordinates from 0 to 1", "source": "painted by make.py in this folder", "license": "made for this project", "files": {"color": "color.jpg", "normal": "normal.jpg", "roughness": "roughness.jpg"}, "size_m": [0.0115, 0.0142]}, open(HERE / "material.json", "w"), indent=1)
