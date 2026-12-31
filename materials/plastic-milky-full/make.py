"""The blurred colors of folded things behind cloudy plastic. One picture is 1.68 m of box walls, as high as a box.   uv run --with numpy --with pillow --with scipy materials/plastic-milky-full/make.py"""
import pathlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
rnd = np.random.default_rng(17); W, H = 2048, 256; base = np.array([0xc2, 0xc8, 0xc9], float)
im = Image.new("RGB", (W, H), (150, 156, 158)); d = ImageDraw.Draw(im); colors = ["#d8d2c4", "#7f8ea3", "#a9b5a0", "#c9a78f", "#5f6f80", "#e4e1da", "#b9908a", "#8a8378", "#c8bd9a", "#6d8a8c"]
x = 0
while x < W:                                               # piles of folded cloth, each up to three quarters of the box
    w = int(rnd.uniform(110, 230)); y = H; top = H * rnd.uniform(0.24, 0.5)
    while y > top: h = int(rnd.uniform(16, 40)); d.rounded_rectangle((x + rnd.uniform(0, 8), y - h, x + w - rnd.uniform(0, 8), y), 8, fill=colors[rnd.integers(len(colors))]); d.line((x + 6, y, x + w - 6, y), fill=(70, 72, 74), width=3); y -= h
    x += w + int(rnd.uniform(2, 16))
a = np.asarray(im, float); a = gaussian_filter(a, (5, 7, 0), mode=("nearest", "wrap", "nearest")) * 0.55 + gaussian_filter(a, (16, 20, 0), mode=("nearest", "wrap", "nearest")) * 0.45
v = np.linspace(1, 0, H)[:, None, None]; k = 0.62 - 0.25 * v ** 2; out = base * (1 - k) + a * k * 1.02
Image.fromarray(out.clip(0, 255).astype("uint8")).save(pathlib.Path(__file__).parent / "color.png")
