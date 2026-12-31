"""Draws a chunky light gray knit: columns of V-shaped stitches in heathered wool. Repeats after 0.24 m. Columns run along v.

    uv run -q --with pillow --with numpy --with scipy materials/knit-gray-light/make.py"""
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE, N, SIZE, COLS, ROWS, MEAN = pathlib.Path(__file__).parent, 1024, 0.24, 30, 40, "#b9b8b5"
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def noise(s, seed): a = gaussian_filter(np.random.default_rng(seed).normal(size=(N, N)), s, mode="wrap"); return a / a.std()
y, x = np.mgrid[0:N, 0:N].astype(float); u, v = (x + noise(14, 1) * 1.1) / N * COLS, (y + noise(14, 2) * 1.1) / N * ROWS
height, fiber = np.zeros((N, N)), np.zeros((N, N)); cw, rh = SIZE / COLS, SIZE / ROWS; col, row = np.floor(u), np.floor(v)
for side in (-1, 1):                                                  # each stitch is two slanted loops that lean together like a V
    lean = np.radians(27) * side; dx = ((u - col) - .5) * cw - side * .235 * cw
    for k in (-1, 0, 1):
        dy = ((v - row) - .5 - k) * rh; along, across = dy * np.cos(lean) - dx * np.sin(lean), dx * np.cos(lean) + dy * np.sin(lean); q, w = along / (rh * .92), across / (cw * .245)
        r = np.sqrt(np.clip(1 - w ** 2 - np.abs(q) ** 3, 0, 1)) * (.86 - .22 * q); m = r > height; height = np.where(m, r, height); fiber = np.where(m, np.sin((w * 1.4 + q * 2.2) * 5), fiber)      # one end tucks under the next stitch
fuzz = noise(.6, 3); z = np.clip(height, 0, 1) + .05 * fiber + .06 * fuzz
tone = (.40 + .60 * np.clip(height, 0, 1) ** .7) * np.exp(.045 * noise(3, 4) + .04 * noise(18, 5) + .035 * fuzz + .03 * fiber); c = lin(MEAN) * tone[..., None]; c *= lin(MEAN) / c.mean((0, 1))
Image.fromarray((srgb(c) * 255 + .5).astype(np.uint8)).save(HERE / "color.jpg", quality=92, subsampling=0)
px = SIZE / N; h = gaussian_filter(z, .9, mode="wrap") * .0014; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / px, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 / px; n = np.dstack([-gx, gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8)).save(HERE / "normal.jpg", quality=92, subsampling=0); Image.fromarray((np.clip(.92 - .05 * z, 0, 1) * 255).astype(np.uint8)).save(HERE / "roughness.jpg", quality=88)
