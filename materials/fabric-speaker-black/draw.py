"""Draws black speaker cloth: a fine even plain weave of round threads.
uv run -q --with numpy --with scipy --with pillow materials/fabric-speaker-black/draw.py"""
import pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = pathlib.Path(__file__).parent; N, SIZE, T = 1024, 0.04, 50                # T threads across
y, x = np.mgrid[0:N, 0:N] / N * T; r = np.random.default_rng(3)
u, v = x % 1 - .5, y % 1 - .5; over = (np.floor(x) + np.floor(y)) % 2
warp = np.sqrt(np.clip(1 - (u / .47) ** 2, 0, 1)) * (0.55 + 0.45 * np.where(over > 0, np.cos(v * np.pi), -np.cos(v * np.pi) * .9))
weft = np.sqrt(np.clip(1 - (v / .47) ** 2, 0, 1)) * (0.55 + 0.45 * np.where(over > 0, -np.cos(u * np.pi) * .9, np.cos(u * np.pi)))
h = np.maximum(warp, weft); h = gaussian_filter(h, 1.2, mode="wrap") + .03 * gaussian_filter(r.standard_normal((N, N)), 2, mode="wrap")
k = 5.0; dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k
n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255).round().astype(np.uint8)).save(HERE / "normal.jpg", quality=93)
Image.fromarray(np.clip(np.array([0x16, 0x16, 0x17]) * (0.25 + 0.95 * h[..., None].clip(0, 1)), 0, 255).astype(np.uint8)).save(HERE / "color.jpg", quality=93)
