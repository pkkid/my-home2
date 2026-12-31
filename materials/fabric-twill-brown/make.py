"""Draws a smooth cotton twill in dark warm brown. Repeats after 0.3 m.

    uv run -q --with pillow --with numpy --with scipy materials/fabric-twill-brown/make.py"""
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE, N, SIZE, T, MEAN = pathlib.Path(__file__).parent, 1024, 0.3, 256, "#43362f"
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def noise(s, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), s, mode="wrap"); return a / a.std()
y, x = np.mgrid[0:N, 0:N].astype(float); u, v = (x + noise(6, 1) * .4) / N * T, (y + noise(6, 2) * .4) / N * T
rib = .5 + .5 * np.cos(2 * np.pi * (u + v) / 4)                      # the diagonal of a 3 by 1 twill
yarn = .5 + .5 * np.cos(2 * np.pi * u); z = rib * .75 + yarn * .25 * rib + .10 * noise(.7, 3)
tone = np.exp(.10 * (z - z.mean()) + .025 * noise((60, .9), 4) + .025 * noise((.9, 60), 5) + .03 * noise(40, 6) + .03 * noise(1, 7))
c = lin(MEAN) * tone[..., None]; c *= lin(MEAN) / c.mean((0, 1)); Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
px = SIZE / N; h = gaussian_filter(z, .5, mode="wrap") * .00010; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.80 - .06 * z + .02 * noise(1, 8) + .02 * noise(50, 9), 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
