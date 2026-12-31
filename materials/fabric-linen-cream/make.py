"""Draws a cream linen-look upholstery cloth with slubby threads. Repeats after 0.5 m.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-linen-cream/make.py"""
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE, N, SIZE, T, MEAN = pathlib.Path(__file__).parent, 2048, 0.5, 440, "#cdbaa3"
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def noise(s, seed, shape=(N, N)): a = gaussian_filter(np.random.default_rng(seed).normal(size=shape), s, mode="wrap"); return a / a.std()
y, x = np.mgrid[0:N, 0:N]; u, v = (x + noise(10, 1) * .9) / N * T, (y + noise(10, 2) * .9) / N * T; i, j = np.floor(u).astype(int) % T, np.floor(v).astype(int) % T
def set_of(seed): return 1 + .17 * noise((0, 45), seed, (T, N)), np.exp(.045 * noise((0, 30), seed + 1, (T, N)) + .035 * np.random.default_rng(seed + 2).normal(size=(T, 1)))
(wa, ta), (wb, tb) = set_of(10), set_of(20); a, b, ca, cb = wa[i, y], wb[j, x], ta[i, y], tb[j, x]
half = lambda f, w: np.sqrt(np.clip(1 - ((f % 1 - .5) / (.55 * np.clip(w, .55, 1.5))) ** 2, 0, 1)); hw, hf = half(u, a) * np.clip(a, .7, 1.4), half(v, b) * np.clip(b, .7, 1.4)
up = gaussian_filter(((i + j) % 2) * 2.0 - 1, .9, mode="wrap"); zw, zf = hw * .85 + up * .5, hf * .85 - up * .5; z = np.maximum(zw, zf); k = 1 / (1 + np.exp(-(zw - zf) * 6)); fuzz = noise(.7, 5)
tone = (ca * k + cb * (1 - k)) * (.80 + .20 * np.clip(z, 0, 1)) * np.exp(.02 * fuzz + .015 * noise(60, 6)); c = lin(MEAN) * tone[..., None] ** np.array([.92, 1, 1.12]); c *= lin(MEAN) / c.mean((0, 1))
Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
px = SIZE / N; h = gaussian_filter(z + .06 * fuzz, .6, mode="wrap") * .00026; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.90 - .05 * z + .02 * fuzz, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
