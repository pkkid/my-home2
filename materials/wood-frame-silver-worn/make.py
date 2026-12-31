"""Antique silver leaf over dark wood, brushed thin along the grain. Grain from wood-espresso (Poly Haven, CC0).
uv run -q --with numpy --with scipy --with pillow materials/wood-frame-silver-worn/make.py"""
import pathlib, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
H = pathlib.Path(__file__).parent; g = np.asarray(Image.open(H.parent / "wood-espresso/color.jpg").convert("L").resize((1024, 1024)), float); g = (g - g.mean()) / g.std(); n = gaussian_filter(np.random.default_rng(2).normal(size=g.shape), (3, 30), mode="wrap"); n /= n.std(); k = np.clip(.66 + .07 * g + .15 * n, 0, 1)[..., None]; c = np.array([0x46, 0x3a, 0x30]) * (1 - k) + np.array([0xa8, 0x92, 0x76]) * k
Image.fromarray(c.astype(np.uint8)).save(H / "color.jpg", quality=92)
